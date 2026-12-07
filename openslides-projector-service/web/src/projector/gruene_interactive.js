// GRUENE: Interaktiver Projektor (Wunsch 7).
//
// If the projector has the setting "gruene_interactive", the projector service
// adds <template class="gruene-interactive"> to #projector-container, see
// pkg/projector/gruene_interactive.go. Then every viewer can change the own
// view of the projector with a toolbar, the mouse wheel and touch gestures:
// zoom the content and scroll in it, also in PDFs. What is projected is still
// decided centrally, and the views of the others do not change.
//
// - Zoom: steps of the zoom of the projector (5 % each), added to the zoom of
//   the projector. It is kept per projector in the sessionStorage of the
//   browser tab, also for later projections.
// - Scroll: until the viewer scrolls, the content follows the scroll position
//   of the projector. With the first scroll gesture every projected slide
//   becomes a normal scroll container at the same position ("own scroll
//   position"). It lasts until the next projection.
// - "Back to the projected view" resets both.
//
// A new projection always ends the own scroll position. If the projector has
// the setting "gruene_interactive_reset" (data-reset on the marker), it also
// resets the zoom.

// Limits of the own zoom in zoom steps of the projector: 50 % to 200 %.
const MIN_ZOOM = -10;
const MAX_ZOOM = 20;
// Font size per zoom step, as in .font-scale of projector.css.
const ZOOM_STEP_PERCENT = 5;
// The toolbar hides this long after the last pointer activity.
const HIDE_DELAY = 3000;
const LEAVE_DELAY = 500;
// The scroll buttons scroll this part of the visible height.
const SCROLL_PAGE = 0.8;
// Pixels per line of wheel events with deltaMode 1 (Firefox).
const WHEEL_LINE = 40;
// A wheel gesture that started the own scroll position is scrolled here until
// it pauses this long. Afterwards the browser scrolls by itself.
const WHEEL_GESTURE_PAUSE = 300;
// Size of the toolbar on the screen, in px, and its distance to the corner.
const TOOLBAR_MAX_WIDTH = 0.9;
const STORAGE_PREFIX = `gruene_projector_zoom_`;

export function createGrueneInteractive(host, container, projectorId, lang, onZoomChange = () => {}) {
  let zoom = loadZoom();
  let ownScroll = false;
  // Comma separated ids of the projected slides at the last update.
  let slideIds = null;
  // Own scroll positions before the content is replaced.
  let saved = null;
  // Saved positions that wait for the style sheet of the new content.
  let restoring = null;
  // Scroll positions of PDFs before the own scroll position, to restore them.
  let followPdfTops = new Map();
  // Directions without anything to scroll until the content changes.
  let cannotScroll = {};
  let active = false;
  let hideTimer = null;
  let manualWheelUntil = 0;

  const percent = new Intl.NumberFormat(lang || undefined, { style: `percent`, maximumFractionDigits: 0 });

  function clampZoom(value) {
    return Math.min(MAX_ZOOM, Math.max(MIN_ZOOM, value));
  }

  function storageKey() {
    return projectorId ? `${STORAGE_PREFIX}${projectorId}` : null;
  }

  function loadZoom() {
    try {
      const value = parseFloat(sessionStorage.getItem(storageKey()));
      return storageKey() && isFinite(value) ? clampZoom(value) : 0;
    } catch {
      return 0;
    }
  }

  function saveZoom() {
    if (!storageKey()) {
      return;
    }

    try {
      if (zoom) {
        sessionStorage.setItem(storageKey(), `${zoom}`);
      } else {
        sessionStorage.removeItem(storageKey());
      }
    } catch {
      // Storage blocked: the zoom only lasts until the page is reloaded.
    }
  }

  function projectorContainer() {
    return container.querySelector(`#projector-container`);
  }

  function marker() {
    return container.querySelector(`#projector-container > template.gruene-interactive`);
  }

  function slidesElement() {
    return container.querySelector(`#slides`);
  }

  // The projected slides without the overlays (countdowns).
  function projectedSlides() {
    return [...container.querySelectorAll(`#slides > .slide`)];
  }

  function pdfContainer(slide) {
    return slide.querySelector(`projector-pdf-viewer #pdf-container`);
  }

  // Scale from px of the projector to px of the screen.
  function screenScale() {
    const projector = container.querySelector(`#projector`);
    if (!projector || !projector.offsetWidth) {
      return 1;
    }

    return projector.getBoundingClientRect().width / projector.offsetWidth || 1;
  }

  function centralScale(element) {
    const scale = parseFloat(getComputedStyle(element).getPropertyValue(`--projector-scale`));
    return isFinite(scale) ? scale : 0;
  }

  // The element that scrolls in the own scroll position for the given target.
  function scrollerOf(target) {
    for (let el = target; el && el.id !== `slides`; el = el.parentElement) {
      if (el.id === `pdf-container` || (el.classList?.contains(`slide`) && el.parentElement?.id === `slides`)) {
        return el;
      }
    }

    return null;
  }

  // The scroll container with the most to scroll, for the scroll buttons.
  function mainScroller() {
    let best = null;
    let bestOverflow = -1;
    for (const slide of projectedSlides()) {
      const scroller = pdfContainer(slide) || slide;
      const overflow = scroller.scrollHeight - scroller.clientHeight;
      if (overflow > bestOverflow) {
        best = scroller;
        bestOverflow = overflow;
      }
    }

    return best;
  }

  function canScroll(scroller, delta) {
    if (!scroller) {
      return false;
    }

    if (delta < 0) {
      return scroller.scrollTop > 0;
    }

    return scroller.scrollTop < scroller.scrollHeight - scroller.clientHeight - 1;
  }

  // An element in the middle of the visible content and its position, to keep
  // the content in place while the layout changes.
  function anchor() {
    const slides = slidesElement();
    if (!slides) {
      return null;
    }

    const rect = slides.getBoundingClientRect();
    const root = typeof container.elementFromPoint === `function` ? container : document;
    const el = root.elementFromPoint(rect.left + rect.width / 2, rect.top + rect.height / 2);
    if (!el || !slides.contains(el) || el.closest(`.gruene-toolbar`)) {
      return null;
    }

    return { el, top: el.getBoundingClientRect().top };
  }

  function keepAnchor(position) {
    if (!position || !position.el.isConnected) {
      return;
    }

    const scroller = scrollerOf(position.el);
    const delta = (position.el.getBoundingClientRect().top - position.top) / screenScale();
    if (scroller && Math.abs(delta) >= 1) {
      scroller.scrollTop += delta;
    }
  }

  function apply() {
    const projector = projectorContainer();
    const slides = slidesElement();
    if (!projector || !slides) {
      return;
    }

    if (!ownScroll) {
      for (const slide of projectedSlides()) {
        slide.scrollTop = 0;
      }
    }

    projector.classList.toggle(`gruene-own-scroll`, ownScroll);
    projector.classList.toggle(`gruene-own-view`, ownScroll || zoom !== 0);
    projector.classList.toggle(`gruene-active`, active);

    if (zoom) {
      slides.style.setProperty(`--projector-scale`, `${centralScale(projector) + zoom}`);
    } else {
      slides.style.removeProperty(`--projector-scale`);
    }

    if (ownScroll) {
      slides.style.setProperty(`--projector-scroll`, `0`);
    } else {
      slides.style.removeProperty(`--projector-scroll`);
    }

    for (const viewer of container.querySelectorAll(`projector-pdf-viewer`)) {
      viewer.grueneSetZoom?.(1 + (zoom * ZOOM_STEP_PERCENT) / 100);
    }

    updateToolbar();
  }

  function enterOwnScroll() {
    if (ownScroll) {
      return;
    }

    const position = anchor();
    followPdfTops = new Map(
      projectedSlides().flatMap(slide => {
        const pdf = pdfContainer(slide);
        return pdf ? [[pdf, pdf.scrollTop]] : [];
      })
    );
    ownScroll = true;
    apply();
    keepAnchor(position);
  }

  function leaveOwnScroll() {
    if (!ownScroll) {
      return;
    }

    ownScroll = false;
    restoring = null;
    apply();
    for (const [pdf, top] of followPdfTops) {
      if (pdf.isConnected) {
        pdf.scrollTop = top;
      }
    }
    followPdfTops = new Map();
  }

  // Restores the own scroll positions after the content was replaced. New
  // content brings its own style sheet, and the slides only scroll after it is
  // loaded. That can take longer than a frame.
  function restoreScroll(positions) {
    const restoreSlides = () => {
      if (!ownScroll) {
        return;
      }

      for (const slide of projectedSlides()) {
        const ratio = positions.slides.get(slide.dataset.id);
        if (ratio !== undefined) {
          slide.scrollTop = ratio * slide.scrollHeight;
        }
      }
    };
    const restoreNow = () => {
      restoreSlides();
      // Once more after the browser laid out the new content.
      requestAnimationFrame(restoreSlides);
    };

    const loading = [...container.querySelectorAll(`link[rel="stylesheet"]`)].filter(link => !link.sheet);
    restoring = loading.length ? positions : null;
    restoreNow();
    let missing = loading.length;
    const loaded = () => {
      missing--;
      if (!missing && restoring === positions) {
        restoring = null;
        restoreNow();
      }
    };
    for (const link of loading) {
      link.addEventListener(`load`, loaded, { once: true });
      link.addEventListener(`error`, loaded, { once: true });
    }

    for (const slide of projectedSlides()) {
      const top = positions.pdfs.get(slide.dataset.id);
      if (top !== undefined) {
        slide.querySelector(`projector-pdf-viewer`)?.grueneSetScrollTop?.(top);
      }
    }
  }

  // Scrolls by delta px of the projector. Starts the own scroll position if
  // there is anything to scroll in this direction. Returns whether it scrolled.
  function scrollOwn(target, delta, smooth) {
    const direction = delta < 0 ? `up` : `down`;
    if (!delta || (!ownScroll && cannotScroll[direction])) {
      return false;
    }

    const wasOwn = ownScroll;
    enterOwnScroll();
    const scroller = (target && scrollerOf(target)) || mainScroller();
    if (!canScroll(scroller, delta)) {
      if (!wasOwn) {
        leaveOwnScroll();
        cannotScroll[direction] = true;
      }
      return false;
    }

    if (smooth) {
      scroller.scrollBy({ top: delta, behavior: `smooth` });
    } else {
      scroller.scrollTop += delta;
    }

    return true;
  }

  function setZoom(value) {
    value = clampZoom(value);
    if (value === zoom) {
      return;
    }

    const position = ownScroll ? anchor() : null;
    zoom = value;
    cannotScroll = {};
    saveZoom();
    apply();
    onZoomChange();
    keepAnchor(position);
  }

  function resetView() {
    zoom = 0;
    cannotScroll = {};
    saveZoom();
    leaveOwnScroll();
    apply();
    onZoomChange();
  }

  // Toolbar

  function createToolbar(projector, labels) {
    const toolbar = document.createElement(`div`);
    toolbar.className = `gruene-toolbar`;
    toolbar.setAttribute(`role`, `toolbar`);
    toolbar.setAttribute(`aria-label`, labels.labelToolbar || ``);
    toolbar.title = labels.labelToolbar || ``;

    const button = (action, icon, label) => {
      const el = document.createElement(`button`);
      el.type = `button`;
      el.className = `gruene-${action}`;
      el.dataset.action = action;
      el.title = label || ``;
      el.setAttribute(`aria-label`, label || ``);
      const iconEl = document.createElement(`span`);
      iconEl.className = `material-icons`;
      iconEl.setAttribute(`aria-hidden`, `true`);
      iconEl.textContent = icon;
      el.appendChild(iconEl);
      return el;
    };
    const separator = () => {
      const el = document.createElement(`span`);
      el.className = `gruene-separator`;
      return el;
    };
    const zoomLevel = document.createElement(`span`);
    zoomLevel.className = `gruene-zoom-level`;

    toolbar.append(
      button(`scroll-up`, `keyboard_arrow_up`, labels.labelScrollUp),
      button(`scroll-down`, `keyboard_arrow_down`, labels.labelScrollDown),
      separator(),
      button(`zoom-out`, `zoom_out`, labels.labelZoomOut),
      zoomLevel,
      button(`zoom-in`, `zoom_in`, labels.labelZoomIn),
      separator(),
      button(`reset`, `replay`, labels.labelReset)
    );
    projector.appendChild(toolbar);
    return toolbar;
  }

  function updateToolbar() {
    const projector = projectorContainer();
    const toolbar = projector?.querySelector(`:scope > .gruene-toolbar`);
    if (!toolbar) {
      return;
    }

    toolbar.querySelector(`.gruene-zoom-level`).textContent = percent.format(1 + (zoom * ZOOM_STEP_PERCENT) / 100);
    toolbar.querySelector(`.gruene-zoom-out`).disabled = zoom <= MIN_ZOOM;
    toolbar.querySelector(`.gruene-zoom-in`).disabled = zoom >= MAX_ZOOM;
    toolbar.querySelector(`.gruene-reset`).disabled = !ownScroll && !zoom;
    projector.classList.toggle(`gruene-cursor`, !host.closest?.(`a`));
    updateToolbarSize(projector, toolbar);
  }

  // The projector is scaled to the available space. The toolbar keeps its size
  // on the screen, but is never wider than the projector.
  function updateToolbarSize(projector, toolbar) {
    const projectorScreenWidth = projector.getBoundingClientRect().width;
    if (!projector.offsetWidth || !projectorScreenWidth || !toolbar.offsetWidth) {
      return;
    }

    const scale = projectorScreenWidth / projector.offsetWidth;
    const fit = Math.min(1, (TOOLBAR_MAX_WIDTH * projectorScreenWidth) / toolbar.offsetWidth);
    toolbar.style.setProperty(`--gruene-ui-scale`, `${fit / scale}`);
  }

  function showToolbar() {
    if (!marker()) {
      return;
    }

    if (!active) {
      active = true;
      projectorContainer()?.classList.add(`gruene-active`);
      updateToolbar();
    }
    clearTimeout(hideTimer);
    hideTimer = setTimeout(hideToolbar, HIDE_DELAY);
  }

  function hideToolbar() {
    clearTimeout(hideTimer);
    const projector = projectorContainer();
    if (projector?.querySelector(`.gruene-toolbar:hover, .gruene-toolbar :focus-visible`)) {
      hideTimer = setTimeout(hideToolbar, HIDE_DELAY);
      return;
    }

    active = false;
    projector?.classList.remove(`gruene-active`);
  }

  // Events

  // The element of the event, also for listeners on the host of the shadow
  // root, where event.target is the host itself.
  function targetOf(event) {
    const target = event.composedPath?.()[0] ?? event.target;
    return target?.nodeType === Node.ELEMENT_NODE ? target : (target?.parentElement ?? null);
  }

  function inProjector(event) {
    return !!marker() && !!targetOf(event)?.closest(`#projector-container`);
  }

  function onPointer(event) {
    if (inProjector(event) && (event.type === `pointerdown` || event.pointerType === `mouse`)) {
      showToolbar();
    }
  }

  function onPointerLeave() {
    clearTimeout(hideTimer);
    hideTimer = setTimeout(hideToolbar, LEAVE_DELAY);
  }

  function onClick(event) {
    const target = targetOf(event);
    const toolbar = target?.closest(`.gruene-toolbar`);
    if (!toolbar) {
      return;
    }

    // The projector can be inside a link, e.g. in the autopilot.
    event.preventDefault();
    event.stopPropagation();

    const button = target.closest(`button`);
    if (!button || button.disabled) {
      return;
    }

    const height = slidesElement()?.clientHeight || 0;
    switch (button.dataset.action) {
      case `scroll-up`:
        scrollOwn(null, -SCROLL_PAGE * height, true);
        break;
      case `scroll-down`:
        scrollOwn(null, SCROLL_PAGE * height, true);
        break;
      case `zoom-out`:
        setZoom(zoom - 1);
        break;
      case `zoom-in`:
        setZoom(zoom + 1);
        break;
      case `reset`:
        resetView();
        break;
    }
    showToolbar();
    // After a click with the mouse or a tap, the toolbar hides again as usual.
    // With the keyboard, the focus stays on the button.
    if (event.detail > 0) {
      button.blur();
    }
  }

  function onWheel(event) {
    const target = targetOf(event);
    const manual = !ownScroll || event.timeStamp < manualWheelUntil;
    if (!manual || !inProjector(event) || event.ctrlKey || target.closest(`.gruene-toolbar`)) {
      // In the own scroll position the browser scrolls by itself.
      return;
    }

    if (Math.abs(event.deltaY) < Math.abs(event.deltaX)) {
      return;
    }

    let delta = event.deltaY;
    if (event.deltaMode === 1) {
      delta *= WHEEL_LINE;
    } else if (event.deltaMode === 2) {
      delta *= slidesElement()?.getBoundingClientRect().height || 0;
    }

    if (scrollOwn(target, delta / screenScale(), false)) {
      event.preventDefault();
      manualWheelUntil = event.timeStamp + WHEEL_GESTURE_PAUSE;
    }
  }

  function onTouchStart(event) {
    const target = targetOf(event);
    if (!inProjector(event) || ownScroll || target.closest(`.gruene-toolbar`)) {
      return;
    }

    if (cannotScroll.up && cannotScroll.down) {
      return;
    }

    // Start the own scroll position before the browser decides what the
    // gesture scrolls, but only if there is anything to scroll.
    enterOwnScroll();
    const scroller = scrollerOf(target) || mainScroller();
    if (!canScroll(scroller, -1) && !canScroll(scroller, 1)) {
      leaveOwnScroll();
      cannotScroll = { up: true, down: true };
    }
  }

  function onResize() {
    updateToolbar();
  }

  // Wheel and touch listeners, only while the projector is interactive,
  // because the browser waits for them before it scrolls. They are on the host
  // element: Chrome only looks for blocking wheel listeners on elements, and
  // drops wheel events if there is one only on the shadow root. The touch
  // listener is blocking, so that the own scroll position starts before the
  // browser decides what the swipe scrolls. It never prevents the default.
  let listening = false;
  function listen(on) {
    if (on === listening) {
      return;
    }

    listening = on;
    const method = on ? `addEventListener` : `removeEventListener`;
    host[method](`wheel`, onWheel, { passive: false });
    host[method](`touchstart`, onTouchStart, { passive: false });
  }

  container.addEventListener(`pointermove`, onPointer);
  container.addEventListener(`pointerdown`, onPointer);
  container.addEventListener(`click`, onClick);
  host.addEventListener(`pointerleave`, onPointerLeave);
  host.addEventListener(`resize`, onResize);
  window.addEventListener(`resize`, onResize);

  return {
    // The own zoom in zoom steps of the projector.
    zoom() {
      return marker() ? zoom : 0;
    },

    // Call before the content of the projector is replaced.
    save() {
      if (restoring) {
        // The positions before the last change are not restored yet.
        saved = restoring;
        return;
      }

      if (!ownScroll) {
        saved = null;
        return;
      }

      saved = { slides: new Map(), pdfs: new Map() };
      for (const slide of projectedSlides()) {
        if (slide.scrollHeight) {
          saved.slides.set(slide.dataset.id, slide.scrollTop / slide.scrollHeight);
        }
        const pdf = pdfContainer(slide);
        if (pdf) {
          saved.pdfs.set(slide.dataset.id, pdf.scrollTop);
        }
      }
    },

    // Call after every change of the content.
    update() {
      const projector = projectorContainer();
      const labels = marker()?.dataset;
      const ids = projectedSlides()
        .map(slide => slide.dataset.id)
        .join(`,`);
      const previousIds = slideIds === null ? null : slideIds.split(`,`);
      const isNewProjection = previousIds !== null && ids.split(`,`).some(id => id && !previousIds.includes(id));
      slideIds = ids;
      cannotScroll = {};

      listen(!!projector && !!labels);
      if (!projector || !labels) {
        // Not interactive (any more).
        ownScroll = false;
        saved = null;
        restoring = null;
        followPdfTops = new Map();
        return;
      }

      if (isNewProjection) {
        ownScroll = false;
        saved = null;
        restoring = null;
        followPdfTops = new Map();
        if (`reset` in labels && zoom) {
          zoom = 0;
          saveZoom();
        }
      }

      if (!projector.querySelector(`:scope > .gruene-toolbar`)) {
        createToolbar(projector, labels);
      }
      apply();

      if (saved && ownScroll) {
        restoreScroll(saved);
      }
      saved = null;
    },

    unregister() {
      clearTimeout(hideTimer);
      container.removeEventListener(`pointermove`, onPointer);
      container.removeEventListener(`pointerdown`, onPointer);
      container.removeEventListener(`click`, onClick);
      listen(false);
      host.removeEventListener(`pointerleave`, onPointerLeave);
      host.removeEventListener(`resize`, onResize);
      window.removeEventListener(`resize`, onResize);
    }
  };
}

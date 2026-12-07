// GRUENE: Interaktiver Projektor (Wunsch 7), Antrag Gegenüberstellung (Wunsch 11).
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
// - Comparison of two motions (Wunsch 11, slide gruene_motion_comparison): in
//   the own scroll position each motion scrolls by itself. The viewer can show
//   only one of them with the full width and switch between them ("view"). It
//   lasts until the next projection.
// - Marks: lines of motion texts can be marked, see gruene_marks.js.
// - "Back to the projected view" resets zoom, scroll position and view, but
//   not the marks.
//
// A new projection always ends the own scroll position and view. If the
// projector has the setting "gruene_interactive_reset" (data-reset on the
// marker), it also resets the zoom.

import { createGrueneMarks } from './gruene_marks.js';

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
// Where to look for an element that keeps the content in place, as parts of
// the visible height of a scroll container.
const ANCHOR_POINTS = [0.5, 0.35, 0.65, 0.2, 0.8];
// Px of the projector per step of the scroll position of the projector in
// motion slides, as #text in projector_motion.css.
const MOTION_SCROLL_STEP = 100;

export function createGrueneInteractive(host, container, projectorId, lang, onViewChange = () => {}) {
  let zoom = loadZoom();
  let ownScroll = false;
  // Comparisons: `both` motions, or only the `left` or the `right` one.
  let view = `both`;
  // Own scroll positions (part of the height) of hidden columns of
  // comparisons, by columnKey().
  let columnTops = new Map();
  let marking = false;
  const marks = createGrueneMarks(container);
  // Comma separated ids of the projected slides at the last update.
  let slideIds = null;
  // Own scroll positions before the content is replaced.
  let saved = null;
  // Saved positions that wait for the style sheet of the new content.
  let restoring = null;
  // Scroll positions of PDFs before the own scroll position, to restore them.
  let followPdfTops = new Map();
  // Scroll containers without anything to scroll in a direction, until the
  // content or the view changes: element => { up, down }.
  let cannotScroll = new WeakMap();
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

  // The columns of a comparison of two motions in the slide.
  function columnsOf(slide) {
    return [...slide.querySelectorAll(`.gruene-comparison-column`)];
  }

  function columnKey(slide, column) {
    return `${slide.dataset.id}/${column.dataset.side}`;
  }

  function isComparison(slide) {
    return columnsOf(slide).length > 1;
  }

  function hasComparison() {
    return projectedSlides().some(isComparison);
  }

  // The columns of the slide that the view shows.
  function shownColumns(slide) {
    const columns = columnsOf(slide);
    return columns.length > 1 && view !== `both` ? columns.filter(column => column.dataset.side === view) : columns;
  }

  // Scale from px of the projector to px of the screen.
  function screenScale() {
    const projector = container.querySelector(`#projector`);
    if (!projector || !projector.offsetWidth) {
      return 1;
    }

    return projector.getBoundingClientRect().width / projector.offsetWidth || 1;
  }

  function centralValue(element, name) {
    const value = element ? parseFloat(getComputedStyle(element).getPropertyValue(name)) : NaN;
    return isFinite(value) ? value : 0;
  }

  function centralScale(element) {
    return centralValue(element, `--projector-scale`);
  }

  // The elements that scroll in the own scroll position of the slide: its PDF,
  // the shown columns of a comparison or the slide itself.
  function slideScrollers(slide) {
    const pdf = pdfContainer(slide);
    if (pdf) {
      return [pdf];
    }

    const columns = shownColumns(slide);
    return columns.length ? columns : [slide];
  }

  function allScrollers() {
    return projectedSlides().flatMap(slideScrollers);
  }

  // The elements that scroll in the own scroll position for the given target.
  function scrollersOf(target) {
    for (let el = target; el && el.id !== `slides`; el = el.parentElement) {
      if (el.id === `pdf-container` || el.classList?.contains(`gruene-comparison-column`)) {
        return [el];
      }

      if (el.classList?.contains(`slide`) && el.parentElement?.id === `slides`) {
        return slideScrollers(el);
      }
    }

    return [];
  }

  // The elements of the slide with the most to scroll, for the scroll buttons.
  function mainScrollers() {
    let best = [];
    let bestOverflow = -1;
    for (const slide of projectedSlides()) {
      const scrollers = slideScrollers(slide);
      const overflow = Math.max(...scrollers.map(scroller => scroller.scrollHeight - scroller.clientHeight));
      if (overflow > bestOverflow) {
        best = scrollers;
        bestOverflow = overflow;
      }
    }

    return best;
  }

  function canScroll(scroller, delta) {
    if (delta < 0) {
      return scroller.scrollTop > 0;
    }

    return scroller.scrollTop < scroller.scrollHeight - scroller.clientHeight - 1;
  }

  function knownUnscrollable(scrollers, directions) {
    return scrollers.every(scroller => directions.every(direction => cannotScroll.get(scroller)?.[direction]));
  }

  function setUnscrollable(scrollers, directions) {
    for (const scroller of scrollers) {
      const known = cannotScroll.get(scroller) ?? {};
      directions.forEach(direction => (known[direction] = true));
      cannotScroll.set(scroller, known);
    }
  }

  // Elements in the middle of the visible content of every scroll container
  // and their positions, to keep the content in place while the layout
  // changes.
  function anchors() {
    const slides = slidesElement();
    if (!slides) {
      return [];
    }

    const bounds = slides.getBoundingClientRect();
    const root = typeof container.elementFromPoint === `function` ? container : document;
    return allScrollers().flatMap(scroller => {
      const rect = scroller.getBoundingClientRect();
      const left = Math.max(rect.left, bounds.left);
      const right = Math.min(rect.right, bounds.right);
      const top = Math.max(rect.top, bounds.top);
      const bottom = Math.min(rect.bottom, bounds.bottom);
      if (right <= left || bottom <= top) {
        return [];
      }

      for (const point of ANCHOR_POINTS) {
        const el = root.elementFromPoint((left + right) / 2, top + point * (bottom - top));
        if (el && el !== scroller && scroller.contains(el) && !el.closest(`.gruene-toolbar`)) {
          return [{ scroller, el, top: el.getBoundingClientRect().top }];
        }
      }

      return [];
    });
  }

  function keepAnchors(positions) {
    const scale = screenScale();
    for (const { scroller, el, top } of positions) {
      if (!el.isConnected || !scroller.getClientRects().length) {
        continue;
      }

      const delta = (el.getBoundingClientRect().top - top) / scale;
      if (Math.abs(delta) >= 1) {
        scroller.scrollTop += delta;
      }
    }
  }

  function apply() {
    const projector = projectorContainer();
    const slides = slidesElement();
    if (!projector || !slides) {
      return;
    }

    for (const slide of projectedSlides()) {
      const columns = columnsOf(slide);
      const comparison = slide.querySelector(`.gruene-comparison`);
      slide.classList.toggle(`gruene-has-columns`, !!comparison);
      comparison?.classList.toggle(`gruene-only-left`, columns.length > 1 && view === `left`);
      comparison?.classList.toggle(`gruene-only-right`, columns.length > 1 && view === `right`);
      if (!ownScroll) {
        slide.scrollTop = 0;
        columns.forEach(column => (column.scrollTop = 0));
      }
    }

    projector.classList.toggle(`gruene-own-scroll`, ownScroll);
    projector.classList.toggle(`gruene-own-view`, ownScroll || zoom !== 0 || view !== `both`);
    projector.classList.toggle(`gruene-active`, active);
    projector.classList.toggle(`gruene-has-comparison`, hasComparison());
    projector.classList.toggle(`gruene-can-mark`, marks.available());
    projector.classList.toggle(`gruene-marking`, marking);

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

    const positions = anchors();
    followPdfTops = new Map(
      projectedSlides().flatMap(slide => {
        const pdf = pdfContainer(slide);
        return pdf ? [[pdf, pdf.scrollTop]] : [];
      })
    );
    ownScroll = true;
    columnTops = new Map();
    apply();
    keepAnchors(positions);
  }

  function leaveOwnScroll() {
    if (!ownScroll) {
      return;
    }

    ownScroll = false;
    restoring = null;
    columnTops = new Map();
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

      for (const [key, scroller] of keyedScrollers()) {
        const ratio = positions.scrollers.get(key);
        if (ratio !== undefined) {
          scroller.scrollTop = ratio * scroller.scrollHeight;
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

  // The scroll containers apart from PDFs, by keys that stay the same when the
  // content is replaced.
  function keyedScrollers() {
    return projectedSlides().flatMap(slide => {
      const columns = columnsOf(slide);
      return columns.length ? columns.map(column => [columnKey(slide, column), column]) : [[slide.dataset.id, slide]];
    });
  }

  // Scrolls by delta px of the projector. Starts the own scroll position if
  // there is anything to scroll in this direction. Returns whether it scrolled.
  function scrollOwn(target, delta, smooth) {
    const direction = delta < 0 ? `up` : `down`;
    const targetScrollers = target ? scrollersOf(target) : [];
    const candidates = targetScrollers.length ? targetScrollers : allScrollers();
    if (!delta || !candidates.length || (!ownScroll && knownUnscrollable(candidates, [direction]))) {
      return false;
    }

    const wasOwn = ownScroll;
    enterOwnScroll();
    const scrollers = (targetScrollers.length ? targetScrollers : mainScrollers()).filter(scroller =>
      canScroll(scroller, delta)
    );
    if (!scrollers.length) {
      if (!wasOwn) {
        leaveOwnScroll();
        setUnscrollable(candidates, [direction]);
      }
      return false;
    }

    for (const scroller of scrollers) {
      if (smooth) {
        scroller.scrollBy({ top: delta, behavior: `smooth` });
      } else {
        scroller.scrollTop += delta;
      }
    }

    return true;
  }

  function setZoom(value) {
    value = clampZoom(value);
    if (value === zoom) {
      return;
    }

    const positions = ownScroll ? anchors() : [];
    zoom = value;
    cannotScroll = new WeakMap();
    saveZoom();
    apply();
    onViewChange();
    keepAnchors(positions);
  }

  // Shows both motions of a comparison, or only the left or the right one.
  function setView(value) {
    if (value === view) {
      return;
    }

    const positions = ownScroll ? anchors() : [];
    const shownBefore = new Set();
    for (const slide of projectedSlides()) {
      for (const column of shownColumns(slide)) {
        shownBefore.add(columnKey(slide, column));
        if (ownScroll && column.scrollHeight) {
          columnTops.set(columnKey(slide, column), column.scrollTop / column.scrollHeight);
        }
      }
    }

    view = value;
    cannotScroll = new WeakMap();
    apply();
    onViewChange();
    keepAnchors(positions);
    if (!ownScroll) {
      return;
    }

    // Columns shown again: back to their own scroll position, or to the
    // scroll position of the projector if the viewer never scrolled them.
    const followTop = centralValue(projectorContainer(), `--projector-scroll`) * MOTION_SCROLL_STEP;
    for (const slide of projectedSlides()) {
      for (const column of shownColumns(slide)) {
        const key = columnKey(slide, column);
        if (!shownBefore.has(key)) {
          const ratio = columnTops.get(key);
          column.scrollTop = ratio === undefined ? followTop : ratio * column.scrollHeight;
        }
      }
    }
  }

  function setMarking(value) {
    marking = value;
    apply();
  }

  function resetView() {
    zoom = 0;
    view = `both`;
    cannotScroll = new WeakMap();
    saveZoom();
    leaveOwnScroll();
    apply();
    onViewChange();
  }

  // Toolbar

  function createToolbar(projector, labels) {
    const toolbar = document.createElement(`div`);
    toolbar.className = `gruene-toolbar`;
    toolbar.setAttribute(`role`, `toolbar`);
    toolbar.setAttribute(`aria-label`, labels.labelToolbar || ``);
    toolbar.title = labels.labelToolbar || ``;

    // Buttons and separators of a group are hidden together, e.g. `view`
    // without a comparison.
    const button = (action, icon, label, group = ``) => {
      const el = document.createElement(`button`);
      el.type = `button`;
      el.className = `gruene-${action}${group ? ` gruene-${group}` : ``}`;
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
    const separator = (group = ``) => {
      const el = document.createElement(`span`);
      el.className = `gruene-separator${group ? ` gruene-${group}` : ``}`;
      return el;
    };
    const zoomLevel = document.createElement(`span`);
    zoomLevel.className = `gruene-zoom-level`;

    toolbar.append(
      button(`scroll-up`, `keyboard_arrow_up`, labels.labelScrollUp),
      button(`scroll-down`, `keyboard_arrow_down`, labels.labelScrollDown),
      separator(`view`),
      button(`show-left`, `looks_one`, labels.labelShowLeft, `view`),
      button(`show-both`, `vertical_split`, labels.labelShowBoth, `view`),
      button(`show-right`, `looks_two`, labels.labelShowRight, `view`),
      separator(`marks`),
      button(`mark`, `border_color`, labels.labelMark, `marks`),
      button(`clear-marks`, `format_clear`, labels.labelClearMarks, `marks`),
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
    toolbar.querySelector(`.gruene-reset`).disabled = !ownScroll && !zoom && view === `both`;
    for (const side of [`left`, `both`, `right`]) {
      toolbar.querySelector(`.gruene-show-${side}`).setAttribute(`aria-pressed`, `${view === side}`);
    }
    toolbar.querySelector(`.gruene-mark`).setAttribute(`aria-pressed`, `${marking}`);
    toolbar.querySelector(`.gruene-clear-marks`).disabled = !marks.count();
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
      if (marking && inProjector(event)) {
        // While marking, a click only marks, also if the projector is inside
        // a link, e.g. in the autopilot.
        event.preventDefault();
        event.stopPropagation();
        if (marks.toggleAt(target, event.clientX, event.clientY)) {
          updateToolbar();
        }
      }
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
      case `show-left`:
        setView(`left`);
        break;
      case `show-both`:
        setView(`both`);
        break;
      case `show-right`:
        setView(`right`);
        break;
      case `mark`:
        setMarking(!marking);
        break;
      case `clear-marks`:
        marks.clear();
        updateToolbar();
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

    const targetScrollers = scrollersOf(target);
    const scrollers = targetScrollers.length ? targetScrollers : allScrollers();
    if (!scrollers.length || knownUnscrollable(scrollers, [`up`, `down`])) {
      return;
    }

    // Start the own scroll position before the browser decides what the
    // gesture scrolls, but only if there is anything to scroll.
    enterOwnScroll();
    if (!scrollers.some(scroller => canScroll(scroller, -1) || canScroll(scroller, 1))) {
      leaveOwnScroll();
      setUnscrollable(scrollers, [`up`, `down`]);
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

      saved = { scrollers: new Map(), pdfs: new Map() };
      for (const [key, scroller] of keyedScrollers()) {
        if (scroller.scrollHeight) {
          saved.scrollers.set(key, scroller.scrollTop / scroller.scrollHeight);
        }
      }
      for (const slide of projectedSlides()) {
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
      cannotScroll = new WeakMap();

      listen(!!projector && !!labels);
      if (!projector || !labels) {
        // Not interactive (any more).
        ownScroll = false;
        view = `both`;
        columnTops = new Map();
        marking = false;
        saved = null;
        restoring = null;
        followPdfTops = new Map();
        marks.clear();
        return;
      }

      if (isNewProjection) {
        ownScroll = false;
        view = `both`;
        columnTops = new Map();
        saved = null;
        restoring = null;
        followPdfTops = new Map();
        if (`reset` in labels && zoom) {
          zoom = 0;
          saveZoom();
        }
      }

      marks.update(isNewProjection);
      if (!hasComparison()) {
        view = `both`;
      }
      if (!marks.available()) {
        marking = false;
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
      marks.unregister();
    }
  };
}

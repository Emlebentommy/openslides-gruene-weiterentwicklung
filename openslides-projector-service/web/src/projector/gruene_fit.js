// GRUENE: Projektor für Projektion optimieren (Wunsch 12).
//
// pkg/projector/slide/gruene_fit.go adds <template class="gruene-fit"> to the
// content of slides that were projected with the option "gruene_fit". For
// these slides this script sets --projector-scale to the largest zoom at which
// the whole content fits on the projector. Only the zoom changes, never the
// aspect ratio of the projector.
//
// data-base on the marker is the zoom of the projector at the time of
// projecting. The zoom buttons of the projector change the fitted zoom by the
// difference to it. The own zoom of an interactive projector (Wunsch 7,
// localZoom) is added as well.

// Limits of the fitted zoom in zoom steps of the projector (5 % font size per
// step): 70 % to 200 %. Content that does not fit at 70 % can still be scrolled.
const MIN_SCALE = -6;
const MAX_SCALE = 20;
// Precision of the search in zoom steps.
const STEP = 0.25;
// Free space below the content in px of the projector.
const BOTTOM_SPACE = 20;
// Second pass after each change, e.g. for stylesheets and fonts loaded later.
const SECOND_PASS_DELAY = 500;

export function createGrueneFit(host, container, localZoom = () => 0) {
  let timer = null;

  function projectorScale() {
    const projectorContainer = container.querySelector(`#projector-container`);
    if (!projectorContainer) {
      return 0;
    }

    const scale = parseFloat(getComputedStyle(projectorContainer).getPropertyValue(`--projector-scale`));
    return isFinite(scale) ? scale : 0;
  }

  // Whether a line of a motion text with line numbers beside the text wraps:
  // then the text is higher than without wrapping.
  function wraps(numberedTexts, whiteSpace) {
    const heights = numberedTexts.map(el => el.offsetHeight);
    numberedTexts.forEach(el => (el.style.whiteSpace = `nowrap`));
    const unwrapped = numberedTexts.map(el => el.offsetHeight);
    numberedTexts.forEach((el, i) => (el.style.whiteSpace = whiteSpace[i]));
    return heights.some((height, i) => height !== unwrapped[i]);
  }

  // Whether the content of the slide fits into #slides at the current zoom.
  function fits(slides, slide, numberedTexts, whiteSpace) {
    const height = Math.max(slide.offsetHeight, slide.scrollHeight);
    if (slide.offsetTop + height > slides.clientHeight - BOTTOM_SPACE) {
      return false;
    }

    for (const el of slide.children) {
      if (el.scrollWidth > el.clientWidth + 1) {
        return false;
      }
    }

    // The line numbers only match if every numbered line stays one line.
    return !wraps(numberedTexts, whiteSpace);
  }

  function fitSlide(slides, slide, marker) {
    const style = slide.style;
    const numberedTexts = [...slide.querySelectorAll(`.motion-text.line-numbers-outside`)];
    const whiteSpace = numberedTexts.map(el => el.style.whiteSpace);
    style.setProperty(`--projector-scroll`, `0`);

    // Binary search for the largest step that fits, MIN_SCALE if none fits.
    let low = 0;
    let high = Math.round((MAX_SCALE - MIN_SCALE) / STEP);
    while (low < high) {
      const mid = Math.ceil((low + high) / 2);
      style.setProperty(`--projector-scale`, `${MIN_SCALE + mid * STEP}`);
      if (fits(slides, slide, numberedTexts, whiteSpace)) {
        low = mid;
      } else {
        high = mid - 1;
      }
    }

    style.removeProperty(`--projector-scroll`);

    const base = parseFloat(marker.dataset.base);
    const offset = isFinite(base) ? projectorScale() - base : 0;
    style.setProperty(`--projector-scale`, `${MIN_SCALE + low * STEP + offset + localZoom()}`);
  }

  function fitAll() {
    const slides = container.querySelector(`#slides`);
    // Not visible, e.g. a hidden preview. The resize observer measures again.
    if (!slides || !slides.clientHeight) {
      return;
    }

    for (const slide of slides.querySelectorAll(`:scope > .slide`)) {
      const marker = slide.querySelector(`:scope > template.gruene-fit`);
      if (marker) {
        fitSlide(slides, slide, marker);
      } else {
        slide.style.removeProperty(`--projector-scale`);
      }
    }
  }

  function update() {
    fitAll();
    clearTimeout(timer);
    timer = setTimeout(fitAll, SECOND_PASS_DELAY);
  }

  // Images and stylesheets of a slide change the size of its content.
  container.addEventListener(`load`, update, true);
  document.fonts?.addEventListener(`loadingdone`, update);
  const resizeObserver = typeof ResizeObserver === `undefined` ? null : new ResizeObserver(() => update());
  resizeObserver?.observe(host);

  return {
    update,
    unregister() {
      clearTimeout(timer);
      container.removeEventListener(`load`, update, true);
      document.fonts?.removeEventListener(`loadingdone`, update);
      resizeObserver?.disconnect();
    }
  };
}

// GRUENE: Antrag Gegenüberstellung (Wunsch 11): mark lines of motion texts.
//
// In the own view of an interactive projector (Wunsch 7), viewers can mark
// lines of the projected motions, e.g. to compare two motions. A click on a
// line marks it, another click removes the mark. The marks are only in this
// browser tab and end with the next projection.
//
// A line is the text between two line numbers (.os-line-number). The motion
// texts of the projector always have them, also if they are hidden. The marks
// use the CSS Custom Highlight API, so the text itself does not change.
// Browsers without it get no button for marks.

const HIGHLIGHT = `gruene-mark`;
// A click this far (px of the screen) above or below a line still marks it.
const LINE_TOLERANCE = 6;

export function grueneMarksSupported() {
  return typeof Highlight === `function` && !!globalThis.CSS?.highlights;
}

// One highlight for all projectors of the page.
function sharedHighlight() {
  let highlight = CSS.highlights.get(HIGHLIGHT);
  if (!highlight) {
    highlight = new Highlight();
    CSS.highlights.set(HIGHLIGHT, highlight);
  }

  return highlight;
}

export function createGrueneMarks(container) {
  const supported = grueneMarksSupported();
  // Marked line numbers per motion text, by textKey().
  let marks = new Map();
  // Ranges of this projector in the shared highlight.
  let ranges = [];

  function motionTexts() {
    return [...container.querySelectorAll(`#slides > .slide .motion-text`)];
  }

  // Key of a motion text that stays the same when the content is replaced:
  // projection, column of a comparison and position in it.
  function textKey(text) {
    const slide = text.closest(`.slide`);
    const column = text.closest(`.gruene-comparison-column`);
    const index = [...(column || slide).querySelectorAll(`.motion-text`)].indexOf(text);
    return `${slide?.dataset.id}/${column?.dataset.side ?? ``}/${index}`;
  }

  function lineNumbers(text) {
    return [...text.querySelectorAll(`.os-line-number`)];
  }

  // The text of a line: from its line number to the next one.
  function lineRange(text, numbers, index) {
    const range = document.createRange();
    range.setStartAfter(numbers[index]);
    if (index + 1 < numbers.length) {
      range.setEndBefore(numbers[index + 1]);
    } else {
      range.setEnd(text, text.childNodes.length);
    }

    return range;
  }

  // The number of the line at the point (px of the screen), or null. Prefers
  // a line on the same row of text, e.g. for a click on a line number.
  function lineAt(text, x, y) {
    const numbers = lineNumbers(text);
    let best = null;
    let bestDistance = Infinity;
    for (let index = 0; index < numbers.length; index++) {
      for (const rect of lineRange(text, numbers, index).getClientRects()) {
        if (!rect.height) {
          continue;
        }

        const dy = Math.max(rect.top - y, y - rect.bottom, 0);
        const dx = Math.max(rect.left - x, x - rect.right, 0);
        if (!dx && !dy) {
          return numbers[index].dataset.lineNumber;
        }

        const distance = dy * 10000 + dx;
        if (dy <= LINE_TOLERANCE && distance < bestDistance) {
          best = numbers[index].dataset.lineNumber;
          bestDistance = distance;
        }
      }
    }

    return best;
  }

  function render() {
    if (!supported) {
      return;
    }

    const highlight = sharedHighlight();
    for (const range of ranges) {
      highlight.delete(range);
    }
    ranges = [];

    for (const text of motionTexts()) {
      const lines = marks.get(textKey(text));
      if (!lines) {
        continue;
      }

      const numbers = lineNumbers(text);
      numbers.forEach((number, index) => {
        if (lines.has(number.dataset.lineNumber)) {
          const range = lineRange(text, numbers, index);
          highlight.add(range);
          ranges.push(range);
        }
      });
    }
  }

  return {
    supported,

    // Whether a projected motion text has lines to mark.
    available() {
      return supported && motionTexts().some(text => text.querySelector(`.os-line-number`));
    },

    count() {
      let count = 0;
      for (const lines of marks.values()) {
        count += lines.size;
      }
      return count;
    },

    // Marks or unmarks the line at the point (px of the screen) in the motion
    // text of the target. Returns whether there was a line.
    toggleAt(target, x, y) {
      const text = target?.closest(`.motion-text`);
      if (!supported || !text) {
        return false;
      }

      const line = lineAt(text, x, y);
      if (line === null || line === undefined) {
        return false;
      }

      const key = textKey(text);
      const lines = marks.get(key) ?? new Set();
      if (lines.has(line)) {
        lines.delete(line);
      } else {
        lines.add(line);
      }

      if (lines.size) {
        marks.set(key, lines);
      } else {
        marks.delete(key);
      }
      render();
      return true;
    },

    clear() {
      marks = new Map();
      render();
    },

    // Call after every change of the content.
    update(isNewProjection) {
      if (isNewProjection) {
        marks = new Map();
      }
      render();
    },

    unregister() {
      marks = new Map();
      render();
    }
  };
}

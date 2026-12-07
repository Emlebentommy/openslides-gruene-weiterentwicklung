// GRUENE: Extensions of the projector of the Gruene fork, combined so that
// projector.js only needs a few changed lines:
// - gruene_interactive.js: Interaktiver Projektor (Wunsch 7), with the views of
//   comparisons and gruene_marks.js for Antrag Gegenüberstellung (Wunsch 11)
// - gruene_fit.js: Projektor für Projektion optimieren (Wunsch 12)
import { createGrueneFit } from './gruene_fit.js';
import { createGrueneInteractive } from './gruene_interactive.js';

export function createGruene(host, container, id, config = {}) {
  let fit = null;
  const interactive = createGrueneInteractive(host, container, id, config.lang, () => fit?.update());
  fit = createGrueneFit(host, container, () => interactive.zoom());

  return {
    // Call before the content of the projector is replaced.
    save() {
      interactive.save();
    },

    // Call after every change of the content or the settings.
    update() {
      interactive.update();
      fit.update();
    },

    unregister() {
      interactive.unregister();
      fit.unregister();
    }
  };
}

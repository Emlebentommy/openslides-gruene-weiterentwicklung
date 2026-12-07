package projector

// GRUENE: Interaktiver Projektor (Wunsch 7).
//
// With projector/gruene_interactive every viewer can zoom and scroll in the own
// view of the projector, see web/src/projector/gruene_interactive.js. The
// content of the projector contains a marker for it with the settings and the
// translated labels of the buttons.

import (
	"html"
	"html/template"
	"strings"

	"github.com/OpenSlides/openslides-projector-service/pkg/i18n"
)

// Labels of the buttons, as data-label-<name> on the marker.
var grueneInteractiveLabels = []struct {
	name string
	text string
}{
	{"toolbar", "Own view, only in this browser"},
	{"zoom-out", "Zoom out"},
	{"zoom-in", "Zoom in"},
	{"scroll-up", "Scroll up"},
	{"scroll-down", "Scroll down"},
	{"reset", "Back to the projected view"},
	// Antrag Gegenüberstellung (Wunsch 11)
	{"show-left", "Show only the left motion"},
	{"show-both", "Show both motions side by side"},
	{"show-right", "Show only the right motion"},
	{"mark", "Mark lines"},
	{"clear-marks", "Remove all marks"},
}

// grueneInteractiveMarker returns the marker if the projector is interactive.
func grueneInteractiveMarker(settings *ProjectorSettings, locale *i18n.ProjectorLocale) template.HTML {
	if !settings.GrueneInteractive {
		return ""
	}

	var marker strings.Builder
	marker.WriteString(`<template class="gruene-interactive"`)
	if settings.GrueneInteractiveReset {
		marker.WriteString(` data-reset`)
	}
	for _, label := range grueneInteractiveLabels {
		marker.WriteString(` data-label-` + label.name + `="` + html.EscapeString(locale.GrueneGet(label.text)) + `"`)
	}
	marker.WriteString(`></template>`)

	return template.HTML(marker.String())
}

package projector

// GRUENE: Tests for the marker of the interactive projector (Wunsch 7).

import (
	"strings"
	"testing"

	"github.com/OpenSlides/openslides-projector-service/pkg/i18n"
	"golang.org/x/text/language"
)

func TestGrueneInteractiveMarker(t *testing.T) {
	locale := i18n.NewLocale(language.English)

	for _, tt := range []struct {
		name     string
		settings ProjectorSettings
		expect   []string
		forbid   []string
	}{
		{
			name:     "not interactive",
			settings: ProjectorSettings{GrueneInteractiveReset: true},
		},
		{
			name:     "interactive",
			settings: ProjectorSettings{GrueneInteractive: true},
			expect: []string{
				`<template class="gruene-interactive" data-label-toolbar="Own view, only in this browser"`,
				` data-label-zoom-out="Zoom out"`,
				` data-label-zoom-in="Zoom in"`,
				` data-label-scroll-up="Scroll up"`,
				` data-label-scroll-down="Scroll down"`,
				` data-label-reset="Back to the projected view"></template>`,
			},
			forbid: []string{`data-reset`},
		},
		{
			name:     "interactive with reset",
			settings: ProjectorSettings{GrueneInteractive: true, GrueneInteractiveReset: true},
			expect:   []string{`<template class="gruene-interactive" data-reset data-label-toolbar=`},
		},
	} {
		t.Run(tt.name, func(t *testing.T) {
			marker := string(grueneInteractiveMarker(&tt.settings, locale))
			if len(tt.expect) == 0 && marker != "" {
				t.Fatalf("expected no marker, got %q", marker)
			}
			for _, part := range tt.expect {
				if !strings.Contains(marker, part) {
					t.Errorf("expected %q in %q", part, marker)
				}
			}
			for _, part := range tt.forbid {
				if strings.Contains(marker, part) {
					t.Errorf("did not expect %q in %q", part, marker)
				}
			}
		})
	}
}

func TestGrueneInteractiveMarkerEscapesLabels(t *testing.T) {
	locale := i18n.NewLocale(language.English)
	locale.SetCustomTranslations(map[string]string{"Zoom in": `Größer "<b>"`})

	marker := string(grueneInteractiveMarker(&ProjectorSettings{GrueneInteractive: true}, locale))
	if !strings.Contains(marker, ` data-label-zoom-in="Größer &#34;&lt;b&gt;&#34;"`) {
		t.Fatalf("label not escaped: %q", marker)
	}
}

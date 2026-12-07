package i18n_test

// GRUENE: Tests for the translations of the Gruene fork (gruene.go).

import (
	"os"
	"path/filepath"
	"testing"

	"github.com/OpenSlides/openslides-projector-service/pkg/i18n"
	"golang.org/x/text/language"
)

func writePoFile(t *testing.T, dir, name, msgid, msgstr string) {
	t.Helper()

	content := `msgid ""
msgstr ""
"Content-Type: text/plain; charset=UTF-8\n"
"Language: de\n"

msgid "` + msgid + `"
msgstr "` + msgstr + `"
`
	if err := os.WriteFile(filepath.Join(dir, name), []byte(content), 0o644); err != nil {
		t.Fatalf("write po: %v", err)
	}
}

// initGrueneFiles creates locale/de/default.po and locale/de/gruene.po in a
// temporary directory and switches to it.
func initGrueneFiles(t *testing.T) {
	initHelloWorldFile(t)
	writePoFile(t, filepath.Join("locale", "de"), "gruene.po", "Zoom in", "Vergrößern")
}

func TestGrueneGetUsesGrueneFile(t *testing.T) {
	initGrueneFiles(t)

	locale := i18n.NewLocale(language.German)

	if got := locale.GrueneGet("Zoom in"); got != "Vergrößern" {
		t.Fatalf("expected %q, got %q", "Vergrößern", got)
	}

	// Get still uses default.po and does not know the texts of gruene.po.
	if got := locale.Get("Hello"); got != "Hallo" {
		t.Fatalf("expected %q from default.po, got %q", "Hallo", got)
	}
	if got := locale.Get("Zoom in"); got != "Zoom in" {
		t.Fatalf("expected untranslated text from Get, got %q", got)
	}
}

func TestGrueneGetFallback(t *testing.T) {
	initGrueneFiles(t)

	for _, lang := range []language.Tag{language.German, language.English} {
		locale := i18n.NewLocale(lang)
		if got := locale.GrueneGet("Unknown text"); got != "Unknown text" {
			t.Fatalf("%s: expected fallback to input string, got %q", lang, got)
		}
	}
}

func TestGrueneGetWithoutDefaultFile(t *testing.T) {
	tmp := t.TempDir()
	poDir := filepath.Join(tmp, "locale", "de")
	if err := os.MkdirAll(poDir, 0o755); err != nil {
		t.Fatalf("mkdir: %v", err)
	}
	writePoFile(t, poDir, "gruene.po", "Zoom in", "Vergrößern")

	oldWd, err := os.Getwd()
	if err != nil {
		t.Fatalf("getwd: %v", err)
	}
	if err := os.Chdir(tmp); err != nil {
		t.Fatalf("chdir: %v", err)
	}
	t.Cleanup(func() {
		_ = os.Chdir(oldWd)
	})

	locale := i18n.NewLocale(language.German)

	if got := locale.GrueneGet("Zoom in"); got != "Vergrößern" {
		t.Fatalf("expected %q, got %q", "Vergrößern", got)
	}
	// gruene.po must not become the domain of Get.
	if got := locale.Get("Zoom in"); got != "Zoom in" {
		t.Fatalf("expected untranslated text from Get, got %q", got)
	}
}

func TestGrueneGetCustomTranslations(t *testing.T) {
	initGrueneFiles(t)

	locale := i18n.NewLocale(language.German)
	locale.SetCustomTranslations(map[string]string{"Vergrößern": "Größer"})

	if got := locale.GrueneGet("Zoom in"); got != "Größer" {
		t.Fatalf("expected custom translation, got %q", got)
	}
}

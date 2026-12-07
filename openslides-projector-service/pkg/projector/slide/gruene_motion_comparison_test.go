package slide

// GRUENE: Tests for the comparison of two motions (Wunsch 11).

import (
	"context"
	"encoding/json"
	"html/template"
	"strings"
	"testing"

	"github.com/OpenSlides/openslides-go/datastore/dsmock"
	"github.com/OpenSlides/openslides-go/datastore/dsmodels"
	"github.com/OpenSlides/openslides-projector-service/pkg/i18n"
	"golang.org/x/text/language"
)

func TestGrueneCompareMotionID(t *testing.T) {
	for _, tt := range []struct {
		name    string
		options string
		expect  int
	}{
		{name: "no options"},
		{name: "empty options", options: `{}`},
		{name: "only the mode", options: `{"mode":"diff"}`},
		{name: "comparison", options: `{"mode":"diff","gruene_compare_motion_id":5}`, expect: 5},
		{name: "id as string", options: `{"gruene_compare_motion_id":"5"}`},
		{name: "negative id", options: `{"gruene_compare_motion_id":-1}`},
		{name: "null", options: `{"gruene_compare_motion_id":null}`},
		{name: "invalid json", options: `{`},
	} {
		t.Run(tt.name, func(t *testing.T) {
			projection := dsmodels.Projection{}
			if tt.options != "" {
				projection.Options = json.RawMessage(tt.options)
			}
			if got := grueneCompareMotionID(&projection); got != tt.expect {
				t.Errorf("got %d, expected %d", got, tt.expect)
			}
		})
	}

	if got := grueneCompareMotionID(nil); got != 0 {
		t.Errorf("got %d for no projection, expected 0", got)
	}
}

func TestGrueneWithoutCompareOption(t *testing.T) {
	projection := dsmodels.Projection{ID: 3, Options: json.RawMessage(`{"mode":"diff","gruene_compare_motion_id":5}`)}
	got, err := grueneWithoutCompareOption(&projection)
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}

	if string(got.Options) != `{"mode":"diff"}` {
		t.Errorf("got options %s", got.Options)
	}
	if got.ID != 3 {
		t.Errorf("got id %d, expected 3", got.ID)
	}
	if string(projection.Options) != `{"mode":"diff","gruene_compare_motion_id":5}` {
		t.Errorf("the options of the original projection changed: %s", projection.Options)
	}
}

const grueneComparisonTestData = `
meeting/1:
	motions_default_line_numbering: outside
	motions_line_length: 80
	motions_enable_text_on_projector: true
	motions_enable_sidebox_on_projector: true
meeting/2:
	motions_line_length: 80
motion/1:
	meeting_id: 1
	sequential_number: 1
	list_of_speakers_id: 1
	state_id: 1
	number: A1
	title: Mobilität im ländlichen Raum
	text: <p>Busse und Bahnen fahren jede Stunde.</p>
motion/2:
	meeting_id: 1
	sequential_number: 2
	list_of_speakers_id: 2
	state_id: 1
	number: A2
	title: Radwege überall
	text: <p>Jeder Ort bekommt einen Radweg.</p>
motion/3:
	meeting_id: 2
	sequential_number: 1
	list_of_speakers_id: 3
	state_id: 2
	number: GEHEIM
	title: Antrag einer anderen Veranstaltung
	text: <p>Vertraulich</p>
`

func TestGrueneMotionComparisonSlide(t *testing.T) {
	// The templates are loaded relative to the root of the service.
	t.Chdir("../../..")
	locale := i18n.NewLocale(language.English)

	render := func(t *testing.T, options string) map[string]any {
		t.Helper()
		fetch := dsmodels.New(dsmock.Stub(dsmock.YAMLData(grueneComparisonTestData)))
		motionID := 1
		data, err := MotionSlideHandler(context.Background(), &projectionRequest{
			ContentObjectID: &motionID,
			Projection:      &dsmodels.Projection{ID: 1, Options: json.RawMessage(options)},
			Fetch:           fetch,
			Locale:          locale,
		})
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
		return data
	}

	html := func(data map[string]any, key string) string {
		value, _ := data[key].(template.HTML)
		return string(value)
	}

	t.Run("two motions of the meeting", func(t *testing.T) {
		data := render(t, `{"mode":"original","gruene_compare_motion_id":2}`)
		if data["_template"] != "gruene_motion_comparison" {
			t.Fatalf("got template %v", data["_template"])
		}
		left, right := html(data, "Left"), html(data, "Right")
		if !strings.Contains(left, "A1") || !strings.Contains(left, "Busse und Bahnen") {
			t.Errorf("left column without motion 1: %s", left)
		}
		if !strings.Contains(right, "A2") || !strings.Contains(right, "Radweg") {
			t.Errorf("right column without motion 2: %s", right)
		}
		if strings.Contains(left+right, `id="sidebox"`) {
			t.Errorf("columns with sidebox")
		}
		if !strings.Contains(left, `mode="original"`) || !strings.Contains(right, `mode="original"`) {
			t.Errorf("columns without the mode of the projection")
		}
		if data["LeftMotionID"] != 1 || data["RightMotionID"] != 2 || data["RightMissing"] != nil {
			t.Errorf("got ids %v and %v, missing %v", data["LeftMotionID"], data["RightMotionID"], data["RightMissing"])
		}
	})

	t.Run("motion of another meeting", func(t *testing.T) {
		data := render(t, `{"gruene_compare_motion_id":3}`)
		if data["RightMissing"] != true || data["Right"] != nil {
			t.Fatalf("expected a missing right column, got %v", data)
		}
		if strings.Contains(html(data, "Left"), "GEHEIM") {
			t.Errorf("motion of another meeting is shown")
		}
	})

	t.Run("motion does not exist", func(t *testing.T) {
		data := render(t, `{"gruene_compare_motion_id":99}`)
		if data["RightMissing"] != true || data["Right"] != nil {
			t.Fatalf("expected a missing right column, got %v", data)
		}
	})

	t.Run("compared with itself", func(t *testing.T) {
		data := render(t, `{"gruene_compare_motion_id":1}`)
		if data["Right"] != nil || data["RightMissing"] != nil || html(data, "Left") == "" {
			t.Fatalf("expected only the left column, got %v", data)
		}
	})

	t.Run("normal motion slide", func(t *testing.T) {
		data := render(t, `{"mode":"original"}`)
		if _, ok := data["_template"]; ok {
			t.Fatalf("expected the normal motion slide, got template %v", data["_template"])
		}
		if data["ShowSidebox"] != true {
			t.Errorf("the normal motion slide lost its sidebox")
		}
	})

	t.Run("complete slide", func(t *testing.T) {
		data := render(t, `{"gruene_compare_motion_id":3}`)
		content, err := grueneRenderSlideTemplate(locale, "gruene_motion_comparison", data)
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
		for _, part := range []string{
			`<div class="gruene-comparison-column" data-side="left" data-motion-id="1">`,
			`<div class="gruene-comparison-column" data-side="right" data-motion-id="3">`,
			`The second motion of the comparison does not exist.`,
		} {
			if !strings.Contains(string(content), part) {
				t.Errorf("expected %q in %s", part, content)
			}
		}
		if strings.Contains(string(content), "Vertraulich") {
			t.Errorf("text of a motion of another meeting is shown")
		}
	})
}

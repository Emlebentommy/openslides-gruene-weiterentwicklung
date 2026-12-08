package slide

// GRUENE: Tests for the women's vote on the poll slides (Weiterentwicklungen II).

import (
	"context"
	"strings"
	"testing"

	"github.com/OpenSlides/openslides-go/datastore/dsmock"
	"github.com/OpenSlides/openslides-go/datastore/dsmodels"
	"github.com/OpenSlides/openslides-projector-service/pkg/i18n"
	"golang.org/x/text/language"
)

func TestGruenePollSlideWomenVote(t *testing.T) {
	// The templates are loaded relative to the root of the service.
	t.Chdir("../../..")
	locale := i18n.NewLocale(language.English)

	for _, tt := range []struct {
		name        string
		womenVote   string
		options     string
		template    string
		expectLabel bool
	}{
		{name: "women's vote", womenVote: "true", template: "poll", expectLabel: true},
		{name: "normal poll", womenVote: "false", template: "poll"},
		{name: "women's vote with single votes", womenVote: "true", options: `{"single_votes":true}`, template: "poll_single_vote", expectLabel: true},
	} {
		t.Run(tt.name, func(t *testing.T) {
			fetch := dsmodels.New(dsmock.Stub(dsmock.YAMLData(`
poll/1:
	title: Wahl der Delegierten
	state: started
	live_voting_enabled: false
	meeting_id: 1
	gruene_women_vote: ` + tt.womenVote + `
`)))
			pollID := 1
			projection := dsmodels.Projection{ID: 1}
			if tt.options != "" {
				projection.Options = []byte(tt.options)
			}
			data, err := GruenePollSlideHandler(context.Background(), &projectionRequest{
				ContentObjectID: &pollID,
				Projection:      &projection,
				Fetch:           fetch,
				Locale:          locale,
			})
			if err != nil {
				t.Fatalf("unexpected error: %v", err)
			}

			if got, want := data["GrueneWomenVote"], tt.womenVote == "true"; got != want {
				t.Errorf("GrueneWomenVote is %v, expected %v", got, want)
			}

			template := "poll"
			if name, ok := data["_template"].(string); ok {
				template = name
			}
			if template != tt.template {
				t.Fatalf("got template %s, expected %s", template, tt.template)
			}

			html, err := grueneRenderSlideTemplate(locale, template, data)
			if err != nil {
				t.Fatalf("rendering: %v", err)
			}

			if got := strings.Contains(string(html), "Women&#39;s vote"); got != tt.expectLabel {
				t.Errorf("label shown: %v, expected %v:\n%s", got, tt.expectLabel, html)
			}
			if !strings.Contains(string(html), "Wahl der Delegierten") {
				t.Errorf("slide without the title:\n%s", html)
			}
		})
	}
}

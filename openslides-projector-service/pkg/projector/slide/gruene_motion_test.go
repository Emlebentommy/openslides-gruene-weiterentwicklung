package slide

import (
	"slices"
	"testing"

	"github.com/OpenSlides/openslides-go/datastore/dsmodels"
)

func TestGrueneBodySubmitters(t *testing.T) {
	for _, tt := range []struct {
		name       string
		motion     dsmodels.Motion
		expect     []string
		expectBody bool
	}{
		{
			name:   "natural person",
			motion: dsmodels.Motion{AdditionalSubmitter: "Ortsverband Mitte"},
		},
		{
			name:       "party body",
			motion:     dsmodels.Motion{GrueneBodyName: "Kreisvorstand"},
			expect:     []string{"Kreisvorstand"},
			expectBody: true,
		},
		{
			name:       "party body with additional submitter",
			motion:     dsmodels.Motion{GrueneBodyName: "Kreisvorstand", AdditionalSubmitter: "Ortsverband Mitte"},
			expect:     []string{"Kreisvorstand", "Ortsverband Mitte"},
			expectBody: true,
		},
	} {
		t.Run(tt.name, func(t *testing.T) {
			got, isBody := grueneBodySubmitters(&tt.motion)
			if isBody != tt.expectBody {
				t.Errorf("got body %v, expected %v", isBody, tt.expectBody)
			}
			if !slices.Equal(got, tt.expect) {
				t.Errorf("got %v, expected %v", got, tt.expect)
			}
		})
	}
}

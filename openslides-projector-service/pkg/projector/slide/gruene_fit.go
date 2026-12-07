package slide

// GRUENE: Projektor für Projektion optimieren (Wunsch 12).
//
// Projections with the option "gruene_fit" get an empty marker at the end of
// their slide content. web/src/projector/gruene_fit.js looks for it and sets
// the largest zoom at which the whole content fits on the projector.

import (
	"encoding/json"
	"fmt"
	"strconv"

	"github.com/OpenSlides/openslides-go/datastore/dsfetch"
	"github.com/OpenSlides/openslides-go/datastore/dsmodels"
)

// grueneFitSlideTypes are the projection types whose zoom can be fitted. Keep
// in sync with GRUENE_FIT_SLIDE_TYPES in the client
// (meetings-component-collector/projection-dialog/gruene-fit-options.ts).
var grueneFitSlideTypes = map[string]bool{
	"agenda_item_list": true,
	"assignment":       true,
	"current_los":      true,
	"list_of_speakers": true,
	"motion":           true,
	"topic":            true,
}

type grueneFitOptions struct {
	Fit  bool               `json:"gruene_fit"`
	Base map[string]float64 `json:"gruene_fit_base"`
}

// grueneFitMarker returns the marker for a projection with the option
// gruene_fit and "" for all other projections.
//
// The client stores the zoom of each projector at the time of projecting in
// gruene_fit_base. The marker carries the value for the projector of this
// projection as data-base, so the zoom buttons of the projector still work:
// they change the fitted zoom by the difference to this value.
func grueneFitMarker(projectionType string, projection *dsmodels.Projection) string {
	if !grueneFitSlideTypes[projectionType] || projection.Stable || len(projection.Options) == 0 {
		return ""
	}

	var options grueneFitOptions
	if err := json.Unmarshal(projection.Options, &options); err != nil {
		// For example a base that is not a number. Fit without a base then.
		var fitOnly struct {
			Fit bool `json:"gruene_fit"`
		}
		if json.Unmarshal(projection.Options, &fitOnly) != nil {
			return ""
		}
		options = grueneFitOptions{Fit: fitOnly.Fit}
	}

	if !options.Fit {
		return ""
	}

	base := ""
	if projectorID, ok := grueneProjectorID(projection); ok {
		if value, ok := options.Base[strconv.Itoa(projectorID)]; ok {
			base = fmt.Sprintf(` data-base="%s"`, strconv.FormatFloat(value, 'f', -1, 64))
		}
	}

	return fmt.Sprintf(`<template class="gruene-fit"%s></template>`, base)
}

// grueneProjectorID returns the projector the projection belongs to.
func grueneProjectorID(projection *dsmodels.Projection) (int, bool) {
	for _, id := range []dsfetch.Maybe[int]{
		projection.CurrentProjectorID,
		projection.PreviewProjectorID,
		projection.HistoryProjectorID,
	} {
		if value, ok := id.Value(); ok {
			return value, true
		}
	}

	return 0, false
}

package slide

import (
	"testing"

	"github.com/OpenSlides/openslides-go/datastore/dsfetch"
	"github.com/OpenSlides/openslides-go/datastore/dsmodels"
)

func TestGrueneFitMarker(t *testing.T) {
	const marker = `<template class="gruene-fit"></template>`

	for _, tt := range []struct {
		name           string
		projectionType string
		projection     dsmodels.Projection
		expect         string
	}{
		{
			name:           "no options",
			projectionType: "motion",
			projection:     dsmodels.Projection{CurrentProjectorID: dsfetch.MaybeValue(3)},
		},
		{
			name:           "other options",
			projectionType: "motion",
			projection: dsmodels.Projection{
				CurrentProjectorID: dsfetch.MaybeValue(3),
				Options:            []byte(`{"mode":"diff"}`),
			},
		},
		{
			name:           "fit off",
			projectionType: "motion",
			projection: dsmodels.Projection{
				CurrentProjectorID: dsfetch.MaybeValue(3),
				Options:            []byte(`{"gruene_fit":false,"gruene_fit_base":{"3":2}}`),
			},
		},
		{
			name:           "fit with base of the projector",
			projectionType: "motion",
			projection: dsmodels.Projection{
				CurrentProjectorID: dsfetch.MaybeValue(3),
				Options:            []byte(`{"mode":"original","gruene_fit":true,"gruene_fit_base":{"1":-4,"3":2}}`),
			},
			expect: `<template class="gruene-fit" data-base="2"></template>`,
		},
		{
			name:           "fit in the queue",
			projectionType: "topic",
			projection: dsmodels.Projection{
				PreviewProjectorID: dsfetch.MaybeValue(4),
				Options:            []byte(`{"gruene_fit":true,"gruene_fit_base":{"4":-1.5}}`),
			},
			expect: `<template class="gruene-fit" data-base="-1.5"></template>`,
		},
		{
			name:           "fit without base for the projector",
			projectionType: "agenda_item_list",
			projection: dsmodels.Projection{
				CurrentProjectorID: dsfetch.MaybeValue(3),
				Options:            []byte(`{"gruene_fit":true,"gruene_fit_base":{"1":2}}`),
			},
			expect: marker,
		},
		{
			name:           "fit with invalid base",
			projectionType: "motion",
			projection: dsmodels.Projection{
				CurrentProjectorID: dsfetch.MaybeValue(3),
				Options:            []byte(`{"gruene_fit":true,"gruene_fit_base":{"3":"<b>"}}`),
			},
			expect: marker,
		},
		{
			name:           "fit for a type without fitting",
			projectionType: "meeting_mediafile",
			projection: dsmodels.Projection{
				CurrentProjectorID: dsfetch.MaybeValue(3),
				Options:            []byte(`{"gruene_fit":true}`),
			},
		},
		{
			name:           "fit for an overlay",
			projectionType: "current_los",
			projection: dsmodels.Projection{
				CurrentProjectorID: dsfetch.MaybeValue(3),
				Options:            []byte(`{"gruene_fit":true}`),
				Stable:             true,
			},
		},
		{
			name:           "invalid options",
			projectionType: "motion",
			projection: dsmodels.Projection{
				CurrentProjectorID: dsfetch.MaybeValue(3),
				Options:            []byte(`{"gruene_fit":"yes"}`),
			},
		},
	} {
		t.Run(tt.name, func(t *testing.T) {
			if got := grueneFitMarker(tt.projectionType, &tt.projection); got != tt.expect {
				t.Errorf("got %q, expected %q", got, tt.expect)
			}
		})
	}
}

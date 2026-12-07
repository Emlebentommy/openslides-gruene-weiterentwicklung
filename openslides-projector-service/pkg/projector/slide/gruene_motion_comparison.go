package slide

// GRUENE: Antrag Gegenüberstellung (Wunsch 11).
//
// A motion projected with the option gruene_compare_motion_id shows a second
// motion beside it, e.g. a motion and an amendment. Each column is the normal
// motion slide (templates/slides/motion.html) with the same mode, but without
// the sidebox, which is too wide for half of the projector. The second motion
// must belong to the same meeting. Otherwise the column only says that it does
// not exist, so that no motion of another meeting can be shown.

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"html/template"

	"github.com/OpenSlides/openslides-go/datastore/dsfetch"
	"github.com/OpenSlides/openslides-go/datastore/dsmodels"
	"github.com/OpenSlides/openslides-projector-service/pkg/i18n"
)

// Option of a motion projection with the id of the second motion. Keep in sync
// with GRUENE_COMPARE_OPTION in the client (projection-dialog/
// gruene-compare-options.ts).
const grueneCompareMotionOption = "gruene_compare_motion_id"

// grueneCompareMotionID returns the id of the motion that the projection shows
// beside its own motion, or 0 for a normal motion slide.
func grueneCompareMotionID(projection *dsmodels.Projection) int {
	if projection == nil || len(projection.Options) == 0 {
		return 0
	}

	var options map[string]json.RawMessage
	if err := json.Unmarshal(projection.Options, &options); err != nil {
		return 0
	}

	var id int
	if err := json.Unmarshal(options[grueneCompareMotionOption], &id); err != nil || id < 0 {
		return 0
	}

	return id
}

// grueneWithoutCompareOption returns a copy of the projection without the
// option, for the slides of the single motions.
func grueneWithoutCompareOption(projection *dsmodels.Projection) (*dsmodels.Projection, error) {
	var options map[string]json.RawMessage
	if err := json.Unmarshal(projection.Options, &options); err != nil {
		return nil, fmt.Errorf("could not parse projection options: %w", err)
	}

	delete(options, grueneCompareMotionOption)
	encoded, err := json.Marshal(options)
	if err != nil {
		return nil, fmt.Errorf("could not encode projection options: %w", err)
	}

	result := *projection
	result.Options = encoded
	return &result, nil
}

// grueneMotionComparisonSlide renders the motion of the projection and the
// motion with compareID side by side.
func grueneMotionComparisonSlide(ctx context.Context, req *projectionRequest, compareID int) (map[string]any, error) {
	if req.ContentObjectID == nil {
		return nil, fmt.Errorf("no motion id provided for slide")
	}

	leftID := *req.ContentObjectID
	projection, err := grueneWithoutCompareOption(req.Projection)
	if err != nil {
		return nil, err
	}

	column := func(motionID int) (template.HTML, error) {
		data, err := MotionSlideHandler(ctx, &projectionRequest{
			ContentObjectID: &motionID,
			Projection:      projection,
			Fetch:           req.Fetch,
			Locale:          req.Locale,
		})
		if err != nil {
			return "", err
		}

		data["ShowSidebox"] = false
		return grueneRenderSlideTemplate(req.Locale, "motion", data)
	}

	leftMeetingID, err := req.Fetch.Motion_MeetingID(leftID).Value(ctx)
	if err != nil {
		return nil, fmt.Errorf("could not load motion %d: %w", leftID, err)
	}

	left, err := column(leftID)
	if err != nil {
		return nil, err
	}

	result := map[string]any{
		"_template":     "gruene_motion_comparison",
		"Left":          left,
		"LeftMotionID":  leftID,
		"RightMotionID": compareID,
	}

	if compareID == leftID {
		return result, nil
	}

	rightMeetingID, err := req.Fetch.Motion_MeetingID(compareID).Value(ctx)
	var doesNotExist dsfetch.DoesNotExistError
	if errors.As(err, &doesNotExist) || (err == nil && rightMeetingID != leftMeetingID) {
		result["RightMissing"] = true
		return result, nil
	}
	if err != nil {
		return nil, fmt.Errorf("could not load motion %d: %w", compareID, err)
	}

	right, err := column(compareID)
	if err != nil {
		return nil, err
	}

	result["Right"] = right
	return result, nil
}

// grueneRenderSlideTemplate renders templates/slides/<name>.html like
// SlideRouter.subscribeProjection in slide.go. Keep the functions in sync.
func grueneRenderSlideTemplate(locale *i18n.ProjectorLocale, name string, data map[string]any) (template.HTML, error) {
	tmplName := fmt.Sprintf("%s.html", name)
	tmpl, err := template.New(tmplName).Funcs(template.FuncMap{
		"RenderIndex": func(i int) int {
			return i + 1
		},
		"Loc": func() *i18n.ProjectorLocale {
			return locale
		},
	}).ParseFiles(fmt.Sprintf("templates/slides/%s", tmplName))
	if err != nil {
		return "", fmt.Errorf("could not load %s template: %w", name, err)
	}

	var content bytes.Buffer
	if err := tmpl.Lookup(tmplName).Execute(&content, data); err != nil {
		return "", fmt.Errorf("could not execute %s template: %w", name, err)
	}

	return template.HTML(content.String()), nil
}

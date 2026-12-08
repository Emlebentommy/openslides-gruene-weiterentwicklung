package slide

// GRUENE: Frauenvotum (Weiterentwicklungen II). Bei einem Frauenvotum zeigen
// die Folien einer Abstimmung „Frauenvotum“ unter dem Titel (templates/slides/
// poll.html, poll_chart.html und poll_single_vote.html).

import (
	"context"
	"fmt"
)

// GruenePollSlideHandler is PollSlideHandler with GrueneWomenVote for the
// templates.
func GruenePollSlideHandler(ctx context.Context, req *projectionRequest) (map[string]any, error) {
	data, err := PollSlideHandler(ctx, req)
	if err != nil || data == nil {
		return data, err
	}

	womenVote, err := req.Fetch.Poll_GrueneWomenVote(*req.ContentObjectID).Value(ctx)
	if err != nil {
		return nil, fmt.Errorf("could not load poll/gruene_women_vote: %w", err)
	}

	data["GrueneWomenVote"] = womenVote
	return data, nil
}

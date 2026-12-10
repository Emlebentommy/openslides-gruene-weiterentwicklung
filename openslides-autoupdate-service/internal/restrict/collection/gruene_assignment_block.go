package collection

// GRUENE: Wahlblöcke (Weiterentwicklungen III, 1).

import (
	"context"
	"fmt"

	"github.com/OpenSlides/openslides-go/datastore/dsfetch"
	"github.com/OpenSlides/openslides-go/perm"
)

// GrueneAssignmentBlock handles restrictions of the collection
// gruene_assignment_block.
//
// The user can see an election block if the user has assignment.can_see in
// its meeting, like the elections.
//
// Mode A: The user can see the election block.
type GrueneAssignmentBlock struct{}

// Name returns the collection name.
func (g GrueneAssignmentBlock) Name() string {
	return "gruene_assignment_block"
}

// MeetingID returns the meetingID for the object.
func (g GrueneAssignmentBlock) MeetingID(ctx context.Context, ds *dsfetch.Fetch, id int) (int, bool, error) {
	meetingID, err := ds.GrueneAssignmentBlock_MeetingID(id).Value(ctx)
	if err != nil {
		return 0, false, fmt.Errorf("getting meetingID: %w", err)
	}

	return meetingID, true, nil
}

// Modes returns the field restricters for the collection.
func (g GrueneAssignmentBlock) Modes(mode string) FieldRestricter {
	switch mode {
	case "A":
		return g.see
	}
	return nil
}

func (g GrueneAssignmentBlock) see(ctx context.Context, ds *dsfetch.Fetch, blockIDs ...int) ([]int, error) {
	return meetingPerm(ctx, ds, g, blockIDs, perm.AssignmentCanSee)
}

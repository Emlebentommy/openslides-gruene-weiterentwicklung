package collection

// GRUENE: Teilnehmende über Sherpa-Regeln (Wunsch 3).

import (
	"context"
	"fmt"

	"github.com/OpenSlides/openslides-go/datastore/dsfetch"
	"github.com/OpenSlides/openslides-go/datastore/dstypes"
	"github.com/OpenSlides/openslides-go/perm"
)

// GrueneSherpaRule handles restrictions of the collection gruene_sherpa_rule.
//
// The user can see a Sherpa rule if the user has the organization management
// level can_manage_users or the permission user.can_manage in the meeting.
//
// Mode A: The user can see the Sherpa rule.
type GrueneSherpaRule struct{}

// Name returns the collection name.
func (g GrueneSherpaRule) Name() string {
	return "gruene_sherpa_rule"
}

// MeetingID returns the meetingID for the object.
func (g GrueneSherpaRule) MeetingID(ctx context.Context, ds *dsfetch.Fetch, id int) (int, bool, error) {
	meetingID, err := ds.GrueneSherpaRule_MeetingID(id).Value(ctx)
	if err != nil {
		return 0, false, fmt.Errorf("getting meetingID: %w", err)
	}

	return meetingID, true, nil
}

// Modes returns the field restricters for the collection.
func (g GrueneSherpaRule) Modes(mode string) FieldRestricter {
	switch mode {
	case "A":
		return g.see
	}
	return nil
}

func (g GrueneSherpaRule) see(ctx context.Context, ds *dsfetch.Fetch, ruleIDs ...int) ([]int, error) {
	return grueneUserManager(ctx, ds, g, ruleIDs)
}

// grueneModeB is mode B of the collection group: the fields about Sherpa
// rules. The user needs the same rights as for the rules.
func (g Group) grueneModeB(ctx context.Context, ds *dsfetch.Fetch, groupIDs ...int) ([]int, error) {
	return grueneUserManager(ctx, ds, g, groupIDs)
}

// grueneUserManager returns the ids if the request user has the organization
// management level can_manage_users or user.can_manage in the meeting of
// the objects.
func grueneUserManager(ctx context.Context, ds *dsfetch.Fetch, r Restricter, ids []int) ([]int, error) {
	requestUser, err := perm.RequestUserFromContext(ctx)
	if err != nil {
		return nil, fmt.Errorf("getting request user: %w", err)
	}

	canManage, err := perm.HasOrganizationManagementLevel(ctx, ds, requestUser, dstypes.User_OrganizationManagementLevelCanManageUsers)
	if err != nil {
		return nil, fmt.Errorf("checking oml: %w", err)
	}

	if canManage {
		return ids, nil
	}

	return meetingPerm(ctx, ds, r, ids, perm.UserCanManage)
}

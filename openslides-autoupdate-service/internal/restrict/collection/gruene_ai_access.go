package collection

// GRUENE: KI-Schnittstelle (Wunsch 13).

import (
	"context"
	"fmt"

	"github.com/OpenSlides/openslides-go/datastore/dsfetch"
	"github.com/OpenSlides/openslides-go/datastore/dstypes"
	"github.com/OpenSlides/openslides-go/perm"
)

// GrueneAiAccess handles restrictions of the collection gruene_ai_access.
//
// Only superadmins can see AI accesses.
//
// Mode A: The user is superadmin.
//
// Mode B: Nobody (the hash of the key).
type GrueneAiAccess struct{}

// Name returns the collection name.
func (g GrueneAiAccess) Name() string {
	return "gruene_ai_access"
}

// MeetingID returns the meetingID for the object.
func (g GrueneAiAccess) MeetingID(ctx context.Context, ds *dsfetch.Fetch, id int) (int, bool, error) {
	return 0, false, nil
}

// Modes returns the field restricters for the collection.
func (g GrueneAiAccess) Modes(mode string) FieldRestricter {
	switch mode {
	case "A":
		return g.see
	case "B":
		return never
	}
	return nil
}

func (g GrueneAiAccess) see(ctx context.Context, ds *dsfetch.Fetch, ids ...int) ([]int, error) {
	requestUser, err := perm.RequestUserFromContext(ctx)
	if err != nil {
		return nil, fmt.Errorf("getting request user: %w", err)
	}

	isSuperadmin, err := perm.HasOrganizationManagementLevel(ctx, ds, requestUser, dstypes.User_OrganizationManagementLevelSuperadmin)
	if err != nil {
		return nil, fmt.Errorf("checking for superadmin: %w", err)
	}

	if isSuperadmin {
		return ids, nil
	}
	return nil, nil
}

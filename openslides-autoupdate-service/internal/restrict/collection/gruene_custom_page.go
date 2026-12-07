package collection

// GRUENE: Eigene Seiten (Wunsch 5).

import (
	"context"
	"fmt"

	"github.com/OpenSlides/openslides-go/datastore/dsfetch"
	"github.com/OpenSlides/openslides-go/perm"
)

// GrueneCustomPage handles restrictions of the collection gruene_custom_page.
//
// The user can see a custom page if the user can see the meeting and any of:
//
//	The user has gruene_custom_page.can_manage.
//	The page is published and gruene_custom_page/group_ids is empty or the
//	user is in one of the groups.
//
// Mode A: The user can see the custom page.
type GrueneCustomPage struct{}

// Name returns the collection name.
func (g GrueneCustomPage) Name() string {
	return "gruene_custom_page"
}

// MeetingID returns the meetingID for the object.
func (g GrueneCustomPage) MeetingID(ctx context.Context, ds *dsfetch.Fetch, id int) (int, bool, error) {
	meetingID, err := ds.GrueneCustomPage_MeetingID(id).Value(ctx)
	if err != nil {
		return 0, false, fmt.Errorf("getting meetingID: %w", err)
	}

	return meetingID, true, nil
}

// Modes returns the field restricters for the collection.
func (g GrueneCustomPage) Modes(mode string) FieldRestricter {
	switch mode {
	case "A":
		return g.see
	}
	return nil
}

func (g GrueneCustomPage) see(ctx context.Context, ds *dsfetch.Fetch, pageIDs ...int) ([]int, error) {
	return eachMeeting(ctx, ds, g, pageIDs, func(meetingID int, ids []int) ([]int, error) {
		canSeeMeeting, err := Collection(ctx, Meeting{}.Name()).Modes("B")(ctx, ds, meetingID)
		if err != nil {
			return nil, fmt.Errorf("can see meeting %d: %w", meetingID, err)
		}

		if len(canSeeMeeting) == 0 {
			return nil, nil
		}

		perms, err := perm.FromContext(ctx, meetingID)
		if err != nil {
			return nil, fmt.Errorf("getting permissions: %w", err)
		}

		if perms.Has(perm.GrueneCustomPageCanManage) {
			return ids, nil
		}

		return eachCondition(ids, func(pageID int) (bool, error) {
			var published bool
			var groupIDs []int
			ds.GrueneCustomPage_Published(pageID).Lazy(&published)
			ds.GrueneCustomPage_GroupIDs(pageID).Lazy(&groupIDs)
			if err := ds.Execute(ctx); err != nil {
				return false, fmt.Errorf("getting published and group_ids of page %d: %w", pageID, err)
			}

			if !published {
				return false, nil
			}

			return len(groupIDs) == 0 || perms.InGroup(groupIDs...), nil
		})
	})
}

// grueneCanSeeCustomPageFile tells if the user can see a custom page that
// shows the meeting mediafile. Everybody who can see the page can see its
// files (meeting_mediafile.go).
func grueneCanSeeCustomPageFile(ctx context.Context, ds *dsfetch.Fetch, meetingMediafileID int) (bool, error) {
	pageIDs, err := ds.MeetingMediafile_GrueneCustomPageIDs(meetingMediafileID).Value(ctx)
	if err != nil {
		return false, fmt.Errorf("getting custom pages: %w", err)
	}

	if len(pageIDs) == 0 {
		return false, nil
	}

	allowed, err := Collection(ctx, GrueneCustomPage{}.Name()).Modes("A")(ctx, ds, pageIDs...)
	if err != nil {
		return false, fmt.Errorf("checking custom pages %v: %w", pageIDs, err)
	}

	return len(allowed) > 0, nil
}

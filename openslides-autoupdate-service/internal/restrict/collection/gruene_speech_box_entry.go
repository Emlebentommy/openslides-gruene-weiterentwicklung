package collection

// GRUENE: Redeboxen (Weiterentwicklungen II).

import (
	"context"
	"fmt"

	"github.com/OpenSlides/openslides-go/datastore/dsfetch"
	"github.com/OpenSlides/openslides-go/perm"
)

// GrueneSpeechBoxEntry handles restrictions of the collection
// gruene_speech_box_entry.
//
// The user can see an entry of a speech box if the user has
// list_of_speakers.can_see, or if the user has list_of_speakers.can_be_speaker
// and the entry is the user's own. So everyone who sees the lists of speakers
// sees how many persons are in each box.
//
// Mode A: The user can see the entry.
//
// Mode B: The user can see the entry and has list_of_speakers.can_manage, or
// the entry is the user's own. These are the fields that tell who is in the
// box.
type GrueneSpeechBoxEntry struct{}

// Name returns the collection name.
func (g GrueneSpeechBoxEntry) Name() string {
	return "gruene_speech_box_entry"
}

// MeetingID returns the meetingID for the object.
func (g GrueneSpeechBoxEntry) MeetingID(ctx context.Context, ds *dsfetch.Fetch, id int) (int, bool, error) {
	meetingID, err := ds.GrueneSpeechBoxEntry_MeetingID(id).Value(ctx)
	if err != nil {
		return 0, false, fmt.Errorf("getting meetingID: %w", err)
	}

	return meetingID, true, nil
}

// Modes returns the field restricters for the collection.
func (g GrueneSpeechBoxEntry) Modes(mode string) FieldRestricter {
	switch mode {
	case "A":
		return g.see
	case "B":
		return g.modeB
	}
	return nil
}

func (g GrueneSpeechBoxEntry) see(ctx context.Context, ds *dsfetch.Fetch, entryIDs ...int) ([]int, error) {
	return eachMeeting(ctx, ds, g, entryIDs, func(meetingID int, ids []int) ([]int, error) {
		perms, err := perm.FromContext(ctx, meetingID)
		if err != nil {
			return nil, fmt.Errorf("getting perms for meeting %d: %w", meetingID, err)
		}

		if perms.Has(perm.ListOfSpeakersCanSee) {
			return ids, nil
		}

		if !perms.Has(perm.ListOfSpeakersCanBeSpeaker) {
			return nil, nil
		}

		return grueneOwnSpeechBoxEntries(ctx, ds, ids)
	})
}

func (g GrueneSpeechBoxEntry) modeB(ctx context.Context, ds *dsfetch.Fetch, entryIDs ...int) ([]int, error) {
	visible, err := g.see(ctx, ds, entryIDs...)
	if err != nil {
		return nil, fmt.Errorf("see speech box entry: %w", err)
	}

	return eachMeeting(ctx, ds, g, visible, func(meetingID int, ids []int) ([]int, error) {
		perms, err := perm.FromContext(ctx, meetingID)
		if err != nil {
			return nil, fmt.Errorf("getting perms for meeting %d: %w", meetingID, err)
		}

		if perms.Has(perm.ListOfSpeakersCanManage) {
			return ids, nil
		}

		return grueneOwnSpeechBoxEntries(ctx, ds, ids)
	})
}

// grueneOwnSpeechBoxEntries returns the entries of the given ones that belong
// to the request user.
func grueneOwnSpeechBoxEntries(ctx context.Context, ds *dsfetch.Fetch, entryIDs []int) ([]int, error) {
	requestUser, err := perm.RequestUserFromContext(ctx)
	if err != nil {
		return nil, fmt.Errorf("getting request user: %w", err)
	}

	if requestUser == 0 {
		return nil, nil
	}

	meetingUserIDs := make([]int, len(entryIDs))
	for i, entryID := range entryIDs {
		ds.GrueneSpeechBoxEntry_MeetingUserID(entryID).Lazy(&meetingUserIDs[i])
	}

	if err := ds.Execute(ctx); err != nil {
		return nil, fmt.Errorf("getting meeting-user ids of speech box entries: %w", err)
	}

	userIDs := make([]int, len(entryIDs))
	for i, meetingUserID := range meetingUserIDs {
		if meetingUserID != 0 {
			ds.MeetingUser_UserID(meetingUserID).Lazy(&userIDs[i])
		}
	}

	if err := ds.Execute(ctx); err != nil {
		return nil, fmt.Errorf("getting user ids of meeting-users: %w", err)
	}

	var own []int
	for i, userID := range userIDs {
		if userID == requestUser {
			own = append(own, entryIDs[i])
		}
	}

	return own, nil
}

package collection

import (
	"context"
	"fmt"

	"github.com/OpenSlides/openslides-go/datastore/dsfetch"
	"github.com/OpenSlides/openslides-go/perm"
)

// grueneModeB is the restriction mode B of speakers in the fork of Bündnis
// 90/Die Grünen (Änderungswunsch Ä4: permissions for individual speaking
// times). It restricts speaker/gruene_speaking_time.
//
// The user can see the speaker (mode A) and has the permission
// list_of_speakers.gruene_can_see_speaking_time, or the speaker is the request
// user. list_of_speakers.gruene_can_manage_speaking_time and
// list_of_speakers.can_manage include the permission.
func (s Speaker) grueneModeB(ctx context.Context, ds *dsfetch.Fetch, speakerIDs ...int) ([]int, error) {
	visible, err := s.see(ctx, ds, speakerIDs...)
	if err != nil {
		return nil, fmt.Errorf("see speaker: %w", err)
	}

	return eachMeeting(ctx, ds, s, visible, func(meetingID int, ids []int) ([]int, error) {
		perms, err := perm.FromContext(ctx, meetingID)
		if err != nil {
			return nil, fmt.Errorf("getting perms for meeting %d: %w", meetingID, err)
		}

		if perms.Has(perm.ListOfSpeakersGrueneCanSeeSpeakingTime) {
			return ids, nil
		}

		return grueneOwnSpeakers(ctx, ds, ids)
	})
}

// grueneOwnSpeakers returns the speakers of the given ones that belong to the
// request user.
func grueneOwnSpeakers(ctx context.Context, ds *dsfetch.Fetch, speakerIDs []int) ([]int, error) {
	requestUser, err := perm.RequestUserFromContext(ctx)
	if err != nil {
		return nil, fmt.Errorf("getting request user: %w", err)
	}

	if requestUser == 0 {
		return nil, nil
	}

	meetingUserIDs := make([]dsfetch.Maybe[int], len(speakerIDs))
	for i, speakerID := range speakerIDs {
		ds.Speaker_MeetingUserID(speakerID).Lazy(&meetingUserIDs[i])
	}

	if err := ds.Execute(ctx); err != nil {
		return nil, fmt.Errorf("getting meeting-user ids of speakers: %w", err)
	}

	userIDs := make([]int, len(speakerIDs))
	for i, meetingUserID := range meetingUserIDs {
		if id, ok := meetingUserID.Value(); ok {
			ds.MeetingUser_UserID(id).Lazy(&userIDs[i])
		}
	}

	if err := ds.Execute(ctx); err != nil {
		return nil, fmt.Errorf("getting user ids of meeting-users: %w", err)
	}

	var own []int
	for i, userID := range userIDs {
		if userID == requestUser {
			own = append(own, speakerIDs[i])
		}
	}

	return own, nil
}

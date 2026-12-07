package collection

import (
	"context"
	"encoding/json"
	"fmt"

	"github.com/OpenSlides/openslides-go/datastore/dsfetch"
	"github.com/OpenSlides/openslides-go/perm"
)

// Applications in the fork of Bündnis 90/Die Grünen (Wunsch 1).
//
// Members apply in an election with an application. The texts of public
// fields are in assignment_candidate/gruene_application (mode A), the texts of
// private fields in assignment_candidate/gruene_application_private (mode B).
// Files of an application are meeting mediafiles with
// gruene_application_candidate_id and gruene_application_field. They follow
// the rule of the texts of their field.

// grueneModeB is the restriction mode B of assignment candidates. It restricts
// assignment_candidate/gruene_application_private.
//
// The user can see the assignment candidate and has the permission
// assignment.can_manage or is the candidate.
func (a AssignmentCandidate) grueneModeB(ctx context.Context, ds *dsfetch.Fetch, assignmentCandidateIDs ...int) ([]int, error) {
	requestUser, err := perm.RequestUserFromContext(ctx)
	if err != nil {
		return nil, fmt.Errorf("getting request user: %w", err)
	}

	allowed, err := a.see(ctx, ds, assignmentCandidateIDs...)
	if err != nil {
		return nil, fmt.Errorf("see assignment candidate: %w", err)
	}

	return eachMeeting(ctx, ds, a, allowed, func(meetingID int, ids []int) ([]int, error) {
		perms, err := perm.FromContext(ctx, meetingID)
		if err != nil {
			return nil, fmt.Errorf("getting permissions: %w", err)
		}

		if perms.Has(perm.AssignmentCanManage) {
			return ids, nil
		}

		if requestUser == 0 {
			return nil, nil
		}

		return eachCondition(ids, func(assignmentCandidateID int) (bool, error) {
			meetingUserID, err := ds.AssignmentCandidate_MeetingUserID(assignmentCandidateID).Value(ctx)
			if err != nil {
				return false, fmt.Errorf("getting meeting user of candidate %d: %w", assignmentCandidateID, err)
			}

			id, ok := meetingUserID.Value()
			if !ok {
				return false, nil
			}

			userID, err := ds.MeetingUser_UserID(id).Value(ctx)
			if err != nil {
				return false, fmt.Errorf("getting user of meeting user %d: %w", id, err)
			}

			return userID == requestUser, nil
		})
	})
}

// grueneCanSeeApplicationFile tells if the meeting mediafile is a file of an
// application that the user can see: if the field is public, the user can see
// the candidate (mode A), if it is private, the user can see the private part
// of the application (mode B).
func grueneCanSeeApplicationFile(ctx context.Context, ds *dsfetch.Fetch, meetingID int, meetingMediafileID int) (bool, error) {
	maybeCandidateID, err := ds.MeetingMediafile_GrueneApplicationCandidateID(meetingMediafileID).Value(ctx)
	if err != nil {
		return false, fmt.Errorf("getting application candidate: %w", err)
	}

	candidateID, ok := maybeCandidateID.Value()
	if !ok {
		return false, nil
	}

	private, err := grueneIsPrivateApplicationField(ctx, ds, meetingID, meetingMediafileID)
	if err != nil {
		return false, fmt.Errorf("checking application field: %w", err)
	}

	mode := "A"
	if private {
		mode = "B"
	}

	allowed, err := Collection(ctx, AssignmentCandidate{}.Name()).Modes(mode)(ctx, ds, candidateID)
	if err != nil {
		return false, fmt.Errorf("checking assignment candidate %d: %w", candidateID, err)
	}

	return len(allowed) == 1, nil
}

// grueneIsPrivateApplicationField tells if the field of an application file is
// private in meeting/gruene_application_fields. Without the setting, the
// default fields of the backend apply, none of them is private. A field that
// is not configured any more counts as private, like its texts in the backend.
func grueneIsPrivateApplicationField(ctx context.Context, ds *dsfetch.Fetch, meetingID int, meetingMediafileID int) (bool, error) {
	key, err := ds.MeetingMediafile_GrueneApplicationField(meetingMediafileID).Value(ctx)
	if err != nil {
		return false, fmt.Errorf("getting application field: %w", err)
	}

	rawFields, err := ds.Meeting_GrueneApplicationFields(meetingID).Value(ctx)
	if err != nil {
		return false, fmt.Errorf("getting application fields of meeting %d: %w", meetingID, err)
	}

	if len(rawFields) == 0 || string(rawFields) == "null" {
		return false, nil
	}

	var fields []struct {
		Key     string `json:"key"`
		Private bool   `json:"private"`
	}
	if err := json.Unmarshal(rawFields, &fields); err != nil {
		return true, nil
	}

	for _, field := range fields {
		if field.Key == key {
			return field.Private, nil
		}
	}

	return true, nil
}

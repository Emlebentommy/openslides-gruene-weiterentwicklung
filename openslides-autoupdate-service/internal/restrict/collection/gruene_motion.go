package collection

import (
	"context"
	"fmt"

	"github.com/OpenSlides/openslides-go/datastore/dsfetch"
	"github.com/OpenSlides/openslides-go/perm"
)

// grueneModeF is the restriction mode F of motions in the fork of Bündnis
// 90/Die Grünen (Wunsch 2: motions by bodies). It restricts
// motion/gruene_body_contact.
//
// The user can see the motion and has the permission motion.can_manage or is a
// submitter of the motion.
func (m Motion) grueneModeF(ctx context.Context, ds *dsfetch.Fetch, motionIDs ...int) ([]int, error) {
	requestUser, err := perm.RequestUserFromContext(ctx)
	if err != nil {
		return nil, fmt.Errorf("getting request user: %w", err)
	}

	allowed, err := m.see(ctx, ds, motionIDs...)
	if err != nil {
		return nil, fmt.Errorf("see motion: %w", err)
	}

	return eachMeeting(ctx, ds, m, allowed, func(meetingID int, ids []int) ([]int, error) {
		perms, err := perm.FromContext(ctx, meetingID)
		if err != nil {
			return nil, fmt.Errorf("getting permissions: %w", err)
		}

		if perms.Has(perm.MotionCanManage) {
			return ids, nil
		}

		return eachCondition(ids, func(motionID int) (bool, error) {
			submitter, err := isSubmitter(ctx, ds, requestUser, motionID)
			if err != nil {
				return false, fmt.Errorf("checking for motion submitter of motion %d: %w", motionID, err)
			}

			return submitter, nil
		})
	})
}

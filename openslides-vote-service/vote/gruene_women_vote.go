package vote

// GRUENE: Frauenvotum (Weiterentwicklungen II).
//
// Bei einem Frauenvotum (poll/gruene_women_vote) stimmen nur Frauen der
// stimmberechtigten Gruppen ab. Es zählt die Person, die abstimmt: bei einer
// übertragenen Stimme die Person, die die Stimme hält. Frau ist, wer das
// Geschlecht mit dem Namen "female" hat.
//
// Das Backend zählt als Stimmberechtigte nur, wessen Stimme eine Frau abgeben
// kann (openslides-backend/…/poll/gruene_women_vote.py).

import (
	"context"
	"fmt"

	"github.com/OpenSlides/openslides-go/datastore/dsfetch"
	"github.com/OpenSlides/openslides-go/datastore/dsmodels"
)

const grueneFemaleGenderName = "female"

// grueneEnsureWomenVote returns an error if the poll is a women's vote and
// the person who votes is not a woman.
func grueneEnsureWomenVote(ctx context.Context, ds *dsfetch.Fetch, poll dsmodels.Poll, requestUser int) error {
	if !poll.GrueneWomenVote {
		return nil
	}

	female, err := grueneIsFemale(ctx, ds, requestUser)
	if err != nil {
		return fmt.Errorf("checking the gender of user %d: %w", requestUser, err)
	}

	if !female {
		return MessageError(ErrNotAllowed, "In a women's vote, only women vote.")
	}

	return nil
}

func grueneIsFemale(ctx context.Context, ds *dsfetch.Fetch, userID int) (bool, error) {
	maybeGenderID, err := ds.User_GenderID(userID).Value(ctx)
	if err != nil {
		return false, fmt.Errorf("fetching gender id: %w", err)
	}

	genderID, ok := maybeGenderID.Value()
	if !ok {
		return false, nil
	}

	name, err := ds.Gender_Name(genderID).Value(ctx)
	if err != nil {
		return false, fmt.Errorf("fetching gender name: %w", err)
	}

	return name == grueneFemaleGenderName, nil
}

// gruenePreloadWomenVote loads the genders of all users who can vote in a
// women's vote, so that a vote needs no database request. Normal polls need
// no further request.
func gruenePreloadWomenVote(ctx context.Context, ds *dsfetch.Fetch, poll dsmodels.Poll, userIDs []*int, delegatedUserIDs []int) error {
	if !poll.GrueneWomenVote {
		return nil
	}

	allUserIDs := make([]int, 0, len(userIDs)+len(delegatedUserIDs))
	for _, userID := range userIDs {
		allUserIDs = append(allUserIDs, *userID)
	}
	allUserIDs = append(allUserIDs, delegatedUserIDs...)

	genderIDs := make([]dsfetch.Maybe[int], len(allUserIDs))
	for i, userID := range allUserIDs {
		ds.User_GenderID(userID).Lazy(&genderIDs[i])
	}

	if err := ds.Execute(ctx); err != nil {
		return fmt.Errorf("preloading gender ids: %w", err)
	}

	seen := make(map[int]bool)
	var dummyString string
	for _, maybeGenderID := range genderIDs {
		genderID, ok := maybeGenderID.Value()
		if !ok || seen[genderID] {
			continue
		}
		seen[genderID] = true
		ds.Gender_Name(genderID).Lazy(&dummyString)
	}

	if err := ds.Execute(ctx); err != nil {
		return fmt.Errorf("preloading gender names: %w", err)
	}

	return nil
}

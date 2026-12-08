package vote_test

// GRUENE: Frauenvotum (Weiterentwicklungen II).

import (
	"context"
	"errors"
	"strings"
	"testing"

	"github.com/OpenSlides/openslides-go/datastore/cache"
	"github.com/OpenSlides/openslides-go/datastore/dsmock"
	"github.com/OpenSlides/openslides-go/datastore/flow"
	"github.com/OpenSlides/openslides-vote-service/backend/memory"
	"github.com/OpenSlides/openslides-vote-service/vote"
)

// grueneWomenVoteData: Anna (user 1) is a woman, Carl (user 2) a man, Dora
// (user 3) has no gender. All three are entitled. Eva (user 4) is a woman
// without the right to vote herself.
func grueneWomenVoteData(womenVote bool, extra string) string {
	womenVoteValue := "false"
	if womenVote {
		womenVoteValue = "true"
	}

	return `
poll/1:
	meeting_id: 1
	entitled_group_ids: [1]
	pollmethod: Y
	global_yes: true
	state: started
	backend: fast
	type: pseudoanonymous
	content_object_id: some_field/1
	sequential_number: 1
	onehundred_percent_base: base
	title: myPoll
	gruene_women_vote: ` + womenVoteValue + `

meeting/1/users_enable_vote_delegations: true

gender:
	1:
		name: male
	2:
		name: female

user:
	1:
		is_present_in_meeting_ids: [1]
		meeting_user_ids: [10]
		gender_id: 2
	2:
		is_present_in_meeting_ids: [1]
		meeting_user_ids: [20]
		gender_id: 1
	3:
		is_present_in_meeting_ids: [1]
		meeting_user_ids: [30]
	4:
		is_present_in_meeting_ids: [1]
		meeting_user_ids: [40]
		gender_id: 2

meeting_user:
	10:
		user_id: 1
		group_ids: [1]
		meeting_id: 1
	20:
		user_id: 2
		group_ids: [1]
		meeting_id: 1
	30:
		user_id: 3
		group_ids: [1]
		meeting_id: 1
	40:
		user_id: 4
		meeting_id: 1

group/1/meeting_user_ids: [10, 20, 30]
` + extra
}

func TestGrueneWomenVote(t *testing.T) {
	for _, tt := range []struct {
		name        string
		womenVote   bool
		extra       string
		requestUser int
		vote        string

		expectAllowed     bool
		expectVotedUserID int
	}{
		{
			name:              "A woman votes",
			womenVote:         true,
			requestUser:       1,
			vote:              `{"value":"Y"}`,
			expectAllowed:     true,
			expectVotedUserID: 1,
		},
		{
			name:        "A man votes",
			womenVote:   true,
			requestUser: 2,
			vote:        `{"value":"Y"}`,
		},
		{
			name:        "Somebody without gender votes",
			womenVote:   true,
			requestUser: 3,
			vote:        `{"value":"Y"}`,
		},
		{
			name:              "A man votes in a normal poll",
			womenVote:         false,
			requestUser:       2,
			vote:              `{"value":"Y"}`,
			expectAllowed:     true,
			expectVotedUserID: 2,
		},
		{
			name:      "A woman votes with the delegated vote of a man",
			womenVote: true,
			extra: `
meeting_user/20/vote_delegated_to_id: 40
meeting_user/40/vote_delegations_from_ids: [20]
`,
			requestUser:       4,
			vote:              `{"user_id":2,"value":"Y"}`,
			expectAllowed:     true,
			expectVotedUserID: 2,
		},
		{
			name:      "A man votes with the delegated vote of a woman",
			womenVote: true,
			extra: `
meeting_user/10/vote_delegated_to_id: 20
meeting_user/20/vote_delegations_from_ids: [10]
`,
			requestUser: 2,
			vote:        `{"user_id":1,"value":"Y"}`,
		},
	} {
		t.Run(tt.name, func(t *testing.T) {
			ctx := context.Background()
			ds := dsmock.NewFlow(
				dsmock.YAMLData(grueneWomenVoteData(tt.womenVote, tt.extra)),
				func(g flow.Getter) flow.Getter { return dsmock.NewCounter(g) },
			)
			counter := ds.Middlewares()[0].(*dsmock.Counter)
			backend := memory.New()
			v, _, _ := vote.New(ctx, backend, backend, cache.New(ds), true)

			if err := v.Start(ctx, 1); err != nil {
				t.Fatalf("Start: %v", err)
			}

			// The preload of Start has to load the genders.
			counter.Reset()

			err := v.Vote(ctx, 1, tt.requestUser, strings.NewReader(tt.vote))

			if counter.Count() != 0 {
				t.Errorf("Vote sent %d requests to the datastore: %v", counter.Count(), counter.Requests())
			}

			if tt.expectAllowed {
				if err != nil {
					t.Fatalf("Vote: %v", err)
				}
				backend.AssertUserHasVoted(t, 1, tt.expectVotedUserID)
				return
			}

			if !errors.Is(err, vote.ErrNotAllowed) {
				t.Fatalf("Vote returned %v, expected ErrNotAllowed", err)
			}

			if got, want := err.Error(), "In a women's vote, only women vote."; got != want {
				t.Errorf("Vote returned message %q, expected %q", got, want)
			}
		})
	}
}

func TestGrueneWomenVotePreload(t *testing.T) {
	// A normal poll needs no request for the genders, a women's vote two.
	ctx := context.Background()
	for _, tt := range []struct {
		womenVote bool
		extra     int
	}{
		{false, 0},
		{true, 2},
	} {
		ds := dsmock.NewFlow(
			dsmock.YAMLData(grueneWomenVoteData(tt.womenVote, "")),
			func(g flow.Getter) flow.Getter { return dsmock.NewCounter(g) },
		)
		counter := ds.Middlewares()[0].(*dsmock.Counter)
		backend := memory.New()
		v, _, _ := vote.New(ctx, backend, backend, cache.New(ds), true)

		counter.Reset()
		if err := v.Start(ctx, 1); err != nil {
			t.Fatalf("Start: %v", err)
		}

		// One request for the poll and three for the upstream preload:
		// without delegations, its third request sends nothing.
		if got, want := counter.Count(), 4+tt.extra; got != want {
			t.Errorf("women vote %v: Start sent %d requests, expected %d: %v", tt.womenVote, got, want, counter.Requests())
		}
	}
}

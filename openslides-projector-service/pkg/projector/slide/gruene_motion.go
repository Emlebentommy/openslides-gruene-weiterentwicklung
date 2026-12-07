package slide

import "github.com/OpenSlides/openslides-go/datastore/dsmodels"

// grueneBodySubmitters returns the submitters of a motion by a party body
// (fork of Bündnis 90/Die Grünen, Wunsch 2). The body is the submitter, not
// the person who submitted the motion for it. The second value is false for
// motions of natural persons.
func grueneBodySubmitters(motion *dsmodels.Motion) ([]string, bool) {
	if motion.GrueneBodyName == "" {
		return nil, false
	}

	submitters := []string{motion.GrueneBodyName}
	if motion.AdditionalSubmitter != "" {
		submitters = append(submitters, motion.AdditionalSubmitter)
	}

	return submitters, true
}

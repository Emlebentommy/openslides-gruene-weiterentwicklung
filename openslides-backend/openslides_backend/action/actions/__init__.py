def prepare_actions_map() -> None:
    """
    This function just imports all action modules so that the actions are
    recognized by the system and the register decorator can do its work.

    New modules have to be added here.
    """
    from . import (  # noqa
        agenda_item,
        assignment,
        assignment_candidate,
        chat_group,
        chat_message,
        committee,
        gender,
        group,
        history_entry,
        history_position,
        list_of_speakers,
        mediafile,
        meeting,
        meeting_mediafile,
        meeting_user,
        motion,
        motion_block,
        motion_category,
        motion_change_recommendation,
        motion_comment,
        motion_comment_section,
        motion_editor,
        motion_state,
        motion_submitter,
        motion_supporter,
        motion_workflow,
        motion_working_group_speaker,
        option,
        organization,
        organization_tag,
        personal_note,
        point_of_order_category,
        poll,
        poll_candidate,
        poll_candidate_list,
        projection,
        projector,
        projector_countdown,
        projector_message,
        speaker,
        structure_level,
        structure_level_list_of_speakers,
        tag,
        theme,
        topic,
        user,
        vote,
    )
    from . import gruene_custom_page  # noqa  # isort: skip  # GRUENE: Wunsch 5
    from . import gruene_sherpa_rule  # noqa  # isort: skip  # GRUENE: Wunsch 3
    from . import gruene_sherpa_committee  # noqa  # isort: skip  # GRUENE: Wunsch 6
    from . import gruene_sherpa_member  # noqa  # isort: skip  # GRUENE: Wunsch 4
    from . import gruene_vote_card  # noqa  # isort: skip  # GRUENE: Wunsch 8
    from . import gruene_ai_access  # noqa  # isort: skip  # GRUENE: Wunsch 13
    from . import gruene_speech_box_entry  # noqa  # isort: skip  # GRUENE: Redeboxen
    from . import gruene_assignment_block  # noqa  # isort: skip  # GRUENE: Wahlblöcke


prepare_actions_map()

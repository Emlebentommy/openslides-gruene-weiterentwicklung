import { ViewModelRelations } from '@app/site/base/base-view-model';
import { BaseHasMeetingUsersViewModel } from '@app/site/pages/meetings/base/base-has-meeting-user-view-model';

import { Permission } from '../../../../../../../../domain/definitions/permission';
import { permissionChildren } from '../../../../../../../../domain/definitions/permission-relations';
import { Group } from '../../../../../../../../domain/models/users/group';
import { HasMeeting } from '../../../../../view-models/has-meeting';
import { ViewMeeting } from '../../../../../view-models/view-meeting';
import { ViewChatGroup } from '../../../../chat/view-models/view-chat-group';
import type { ViewGrueneCustomPage } from '../../../../gruene-custom-pages/view-models/view-gruene-custom-page'; // GRUENE
import { ViewMediafile } from '../../../../mediafiles/view-models/view-mediafile';
import { ViewMotionCommentSection } from '../../../../motions/modules/comments/view-models/view-motion-comment-section';
import { ViewPoll } from '../../../../polls/view-models/view-poll';
import type { ViewGrueneSherpaRule } from '../../../pages/gruene-sherpa/view-models/view-gruene-sherpa-rule'; // GRUENE

export class ViewGroup extends BaseHasMeetingUsersViewModel<Group> {
    public static COLLECTION = Group.COLLECTION;

    public get group(): Group {
        return this._model;
    }

    public hasPermission(perm: Permission): boolean {
        return (
            this.isAdminGroup ||
            this.permissions?.some(permission => permission === perm || permissionChildren[permission]?.includes(perm))
        );
    }
}
interface IGroupRelations {
    default_group_for_meeting: ViewMeeting;
    admin_group_for_meeting: ViewMeeting;
    anonymous_group_for_meeting: ViewMeeting;
    meeting_mediafile_access_groups: ViewMediafile[];
    meeting_mediafile_inherited_access_groups: ViewMediafile[];
    read_comment_sections: ViewMotionCommentSection[];
    write_comment_sections: ViewMotionCommentSection[];
    read_chat_groups: ViewChatGroup[];
    write_chat_groups: ViewChatGroup[];
    gruene_custom_pages: ViewGrueneCustomPage[]; // GRUENE: Eigene Seiten (Wunsch 5)
    gruene_sherpa_rules: ViewGrueneSherpaRule[]; // GRUENE: Sherpa-Regeln (Wunsch 3)
    polls: ViewPoll[];
    used_as_motion_poll_default?: ViewMeeting;
    used_as_assignment_poll_default?: ViewMeeting;
    used_as_topic_poll_default?: ViewMeeting;
}
export interface ViewGroup extends Group, ViewModelRelations<IGroupRelations>, HasMeeting {}

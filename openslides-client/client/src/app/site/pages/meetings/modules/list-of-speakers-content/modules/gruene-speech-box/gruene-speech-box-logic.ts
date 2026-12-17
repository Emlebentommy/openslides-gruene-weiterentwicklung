// GRUENE: Redeboxen (Weiterentwicklungen II). Logic of the speech box without
// Angular, see gruene-speech-box-logic.spec.ts.
import { Id } from '@app/domain/definitions/key-types';
import {
    GRUENE_SPEECH_BOX_OPEN,
    GRUENE_SPEECH_BOX_WOMEN,
    GrueneSpeechBox
} from '@app/domain/models/gruene-speech-box/gruene-speech-box-entry';
import { SpeechState } from '@app/domain/models/speakers/speech-state';
import { _ } from '@ngx-translate/core';

/** The most participants that can be drawn at once (as in the backend). */
export const GRUENE_MAX_DRAW = 1000;

/** The name of the gender that may go into the box for women. */
export const GRUENE_FEMALE_GENDER_NAME = `female`;

export interface GrueneBoxEntryData {
    id: Id;
    box: GrueneSpeechBox;
    /** Only known for the own entry and for those who manage the list. */
    meeting_user_id?: Id;
    created?: number;
}

export interface GrueneSpeakerData {
    meeting_user_id?: Id;
    begin_time?: number;
    point_of_order?: boolean;
    speech_state?: SpeechState;
    answer?: boolean;
    answer_to_id?: Id;
}

export interface GrueneBoxCounts {
    open: number;
    women: number;
    total: number;
}

/**
 * The entries of a list of speakers: only those that the list still names.
 * When entries are drawn or taken out, the autoupdate sends just the shorter
 * list of ids, so the deleted entries can stay in the client's store.
 */
export function grueneEntriesOfList<T extends GrueneBoxEntryData & { list_of_speakers_id?: Id }>(
    entries: T[],
    listOfSpeakersId: Id | null | undefined,
    entryIds: Id[] | null | undefined
): T[] {
    if (!listOfSpeakersId) {
        return [];
    }
    const ids = new Set(entryIds ?? []);
    return entries.filter(entry => entry.list_of_speakers_id === listOfSpeakersId && ids.has(entry.id));
}

export function grueneCountEntries(entries: GrueneBoxEntryData[]): GrueneBoxCounts {
    const women = entries.filter(entry => entry.box === GRUENE_SPEECH_BOX_WOMEN).length;
    return { open: entries.length - women, women, total: entries.length };
}

/** The entries in the order in which the participants went in. */
export function grueneSortEntries<T extends GrueneBoxEntryData>(entries: T[]): T[] {
    return [...entries].sort((a, b) => (a.created ?? 0) - (b.created ?? 0) || a.id - b.id);
}

/** The entries of one box in the order in which the participants went in. */
export function grueneEntriesOfBox<T extends GrueneBoxEntryData>(entries: T[], box: GrueneSpeechBox): T[] {
    return grueneSortEntries(
        entries.filter(entry => (entry.box === GRUENE_SPEECH_BOX_WOMEN) === (box === GRUENE_SPEECH_BOX_WOMEN))
    );
}

/**
 * A speech for which participants have to go through the speech box: not a
 * point of order, an interposed question, an intervention or an answer. The
 * same rule as in the backend (speaker/gruene_speech_box.py).
 */
export function grueneIsNormalSpeech(speaker: GrueneSpeakerData): boolean {
    return (
        !speaker.point_of_order &&
        speaker.speech_state !== SpeechState.INTERPOSED_QUESTION &&
        speaker.speech_state !== SpeechState.INTERVENTION &&
        !speaker.answer_to_id &&
        !speaker.answer
    );
}

/** Whether the participant waits on the list of speakers with a normal speech. */
export function grueneIsWaiting(speakers: GrueneSpeakerData[], meetingUserId: Id | null): boolean {
    return (
        !!meetingUserId &&
        speakers.some(
            speaker => speaker.meeting_user_id === meetingUserId && !speaker.begin_time && grueneIsNormalSpeech(speaker)
        )
    );
}

/** The list of speakers shows this hint itself, above the buttons. */
export const GRUENE_PRESENCE_HINT = _(`You have to be present to add yourself.`);

export interface GrueneOwnBoxInput {
    /** The operator may put themselves on lists of speakers. */
    canEnter: boolean;
    meetingUserId: Id | null;
    /** The entries of the list of speakers the operator can see. */
    entries: GrueneBoxEntryData[];
    speakers: GrueneSpeakerData[];
    allowMultipleSpeakers: boolean;
    closed: boolean;
    canManage: boolean;
    /** The operator is present or does not have to be. */
    present: boolean;
    quoted: boolean;
    female: boolean;
}

export interface GrueneBoxButton {
    box: GrueneSpeechBox;
    label: string;
    /** Why the box cannot be chosen, or null. */
    disabledReason: string | null;
}

export interface GrueneOwnBoxState {
    /** The own entry, if the operator is in a box. */
    ownEntry: GrueneBoxEntryData | null;
    /** The buttons to go into a box, empty if the operator cannot go in. */
    buttons: GrueneBoxButton[];
}

/** What the operator can do with the speech box of a list of speakers. */
export function grueneOwnBoxState(input: GrueneOwnBoxInput): GrueneOwnBoxState {
    const ownEntry =
        (input.meetingUserId && input.entries.find(entry => entry.meeting_user_id === input.meetingUserId)) || null;
    if (
        ownEntry ||
        !input.canEnter ||
        !input.meetingUserId ||
        (!input.allowMultipleSpeakers && grueneIsWaiting(input.speakers, input.meetingUserId))
    ) {
        return { ownEntry, buttons: [] };
    }
    let reason: string | null = null;
    if (!input.present) {
        reason = GRUENE_PRESENCE_HINT;
    } else if (input.closed && !input.canManage) {
        reason = _(`The list of speakers is closed.`);
    }
    if (!input.quoted) {
        return {
            ownEntry,
            buttons: [{ box: GRUENE_SPEECH_BOX_OPEN, label: _(`Into the speech box`), disabledReason: reason }]
        };
    }
    return {
        ownEntry,
        buttons: [
            { box: GRUENE_SPEECH_BOX_OPEN, label: _(`Into the open box`), disabledReason: reason },
            {
                box: GRUENE_SPEECH_BOX_WOMEN,
                label: _(`Into the box for women`),
                disabledReason: reason ?? (input.female ? null : _(`Only women can go into the speech box for women.`))
            }
        ]
    };
}

/**
 * The reasons why boxes cannot be chosen, each once, shown below the buttons.
 * Without the presence hint, which the list of speakers shows itself.
 */
export function grueneButtonHints(buttons: GrueneBoxButton[]): string[] {
    const hints = buttons
        .map(button => button.disabledReason)
        .filter((reason): reason is string => !!reason && reason !== GRUENE_PRESENCE_HINT);
    return [...new Set(hints)];
}

/** The text for the own entry. */
export function grueneOwnEntryText(entry: GrueneBoxEntryData, quoted: boolean): string {
    if (!quoted) {
        return _(`You are in the speech box.`);
    }
    return entry.box === GRUENE_SPEECH_BOX_WOMEN ? _(`You are in the box for women.`) : _(`You are in the open box.`);
}

/** A number of participants to draw between 1 and the number of entries. */
export function grueneDrawCount(value: unknown, total: number): number {
    const max = Math.max(1, Math.min(total, GRUENE_MAX_DRAW));
    const count = Math.floor(Number(value));
    if (!Number.isFinite(count) || count < 1) {
        return 1;
    }
    return Math.min(count, max);
}

/** The names of the drawn participants in the order of the draw. */
export function grueneDrawnNames(
    drawnMeetingUserIds: Id[],
    entries: { meeting_user_id?: Id; name: string }[],
    unknown: string
): string[] {
    return drawnMeetingUserIds.map(
        meetingUserId => entries.find(entry => entry.meeting_user_id === meetingUserId)?.name || unknown
    );
}

// Ä1 (Weiterentwicklungen II): Die Redeleitung setzt Personen in eine Redebox
// und sieht, wer bei der nächsten Ziehung übersprungen wird.

/** Why a participant in the box is skipped in the next draw. */
export type GrueneSkipReason = `waiting` | `absent`;

export const GRUENE_SKIP_REASON_TEXTS: Record<GrueneSkipReason, string> = {
    waiting: _(`On the list of speakers`),
    absent: _(`Not present`)
};

export interface GrueneSkipInput {
    meetingUserId: Id | null | undefined;
    speakers: GrueneSpeakerData[];
    allowMultipleSpeakers: boolean;
    /** Only present participants may be on the list of speakers. */
    presentOnly: boolean;
    /** Whether the participant is present, null if unknown. */
    present: boolean | null;
}

/**
 * Why the participant of an entry is skipped in the next draw and stays in
 * the box, or null. The same rules as the draw in the backend
 * (list_of_speakers.gruene_draw_speech_box).
 */
export function grueneSkipReason(input: GrueneSkipInput): GrueneSkipReason | null {
    if (!input.allowMultipleSpeakers && grueneIsWaiting(input.speakers, input.meetingUserId ?? null)) {
        return `waiting`;
    }
    if (input.presentOnly && input.present === false) {
        return `absent`;
    }
    return null;
}

export interface GrueneParticipantData {
    /** The id of the user. */
    id: Id;
    /** The participant in this meeting, null if the user is not in it. */
    meetingUserId: Id | null;
    present: boolean;
    female: boolean;
}

export interface GrueneAddInput {
    users: GrueneParticipantData[];
    /** The entries of the list of speakers, with meeting_user_id. */
    entries: GrueneBoxEntryData[];
    speakers: GrueneSpeakerData[];
    allowMultipleSpeakers: boolean;
    presentOnly: boolean;
    /** The participants are to go into the box for women. */
    womenBox: boolean;
}

/**
 * The users that those who manage the list of speakers cannot put into the
 * box: who is already in a box of this list, who waits on the list of
 * speakers (unless several speeches are allowed), who is absent if only
 * present participants may speak, and for the box for women everybody
 * without the gender "female". The same rules as gruene_speech_box_entry.create.
 */
export function grueneNotAddableUserIds(input: GrueneAddInput): Id[] {
    const inBox = new Set(input.entries.map(entry => entry.meeting_user_id).filter(id => !!id));
    return input.users
        .filter(
            user =>
                !user.meetingUserId ||
                inBox.has(user.meetingUserId) ||
                (!input.allowMultipleSpeakers && grueneIsWaiting(input.speakers, user.meetingUserId)) ||
                (input.presentOnly && !user.present) ||
                (input.womenBox && !user.female)
        )
        .map(user => user.id);
}

/** The label of the search to put participants into a box. */
export function grueneAddLabel(quoted: boolean, box: GrueneSpeechBox): string {
    if (!quoted) {
        return _(`Put a participant into the speech box`);
    }
    return box === GRUENE_SPEECH_BOX_WOMEN
        ? _(`Put a participant into the box for women`)
        : _(`Put a participant into the open box`);
}

/**
 * The box the next draw takes its first participant from, or null if nobody
 * can be drawn. Like the draw in the backend: the box whose turn it is, or
 * the other one if it has nobody who can be drawn.
 */
export function grueneNextBox(womenNext: boolean, drawableWomen: number, drawableOpen: number): GrueneSpeechBox | null {
    if (!drawableWomen && !drawableOpen) {
        return null;
    }
    if (womenNext) {
        return drawableWomen ? GRUENE_SPEECH_BOX_WOMEN : GRUENE_SPEECH_BOX_OPEN;
    }
    return drawableOpen ? GRUENE_SPEECH_BOX_OPEN : GRUENE_SPEECH_BOX_WOMEN;
}

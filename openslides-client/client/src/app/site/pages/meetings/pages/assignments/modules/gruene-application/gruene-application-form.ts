// GRUENE (Wunsch 1): Logic of the application form. Kept free of Angular
// services, so that it can be tested on its own.
import type { Id } from '@app/domain/definitions/key-types';
import {
    GRUENE_APPLICATION_FILE_TYPES,
    GRUENE_APPLICATION_MAX_FILE_SIZE,
    GrueneApplicationField,
    grueneIsEmptyText
} from '@app/domain/models/assignments/gruene-application';
import { _ } from '@ngx-translate/core';

import type { ViewMeetingMediafile } from '../../../mediafiles/view-models/view-meeting-mediafile';
import type { GrueneApplicationFile, GrueneApplicationPayload } from './definitions';

/**
 * File extensions that can be chosen per field type. The backend checks the
 * content of the file too.
 */
const FILE_EXTENSIONS: Record<string, string[]> = {
    image: [`jpg`, `jpeg`, `png`, `gif`, `webp`],
    pdf: [`pdf`]
};

export interface GrueneUpload extends GrueneApplicationFile {
    /**
     * The file as data URL, for the preview.
     */
    dataUrl: string;
}

/**
 * State of a file field in the form.
 */
export interface GrueneFileState {
    existing: ViewMeetingMediafile | null;
    upload: GrueneUpload | null;
    removed: boolean;
}

export interface GrueneFilePreview {
    src: string;
    name: string;
}

/**
 * A text for the user that still has to be translated.
 */
export interface GrueneFormMessage {
    text: string;
    params?: Record<string, unknown>;
}

export function grueneIsFileField(field: GrueneApplicationField): boolean {
    return GRUENE_APPLICATION_FILE_TYPES.includes(field.type);
}

export function grueneMaxMegabytes(field: GrueneApplicationField): number {
    return Math.round((GRUENE_APPLICATION_MAX_FILE_SIZE[field.type] ?? 0) / (1024 * 1024));
}

/**
 * The hint next to the button to choose a file.
 */
export function grueneFileHint(field: GrueneApplicationField): GrueneFormMessage {
    const params = { size: grueneMaxMegabytes(field) };
    if (field.type === `image`) {
        return { text: _(`JPG, PNG, GIF or WebP, at most {{size}} MB`), params };
    }
    return { text: _(`PDF, at most {{size}} MB`), params };
}

/**
 * Checks the name and size of a chosen file. Returns the error or null.
 */
export function grueneCheckFile(
    field: GrueneApplicationField,
    file: Pick<File, `name` | `size`>
): GrueneFormMessage | null {
    const extension = file.name.split(`.`).pop()?.toLowerCase() ?? ``;
    if (!(FILE_EXTENSIONS[field.type] ?? []).includes(extension)) {
        return {
            text:
                field.type === `image`
                    ? _(`Please choose a JPG, PNG, GIF or WebP file.`)
                    : _(`Please choose a PDF file.`)
        };
    }
    if (!file.size) {
        return { text: _(`The file is empty.`) };
    }
    if (file.size > (GRUENE_APPLICATION_MAX_FILE_SIZE[field.type] ?? 0)) {
        return { text: _(`The file is too large (at most {{size}} MB).`), params: { size: grueneMaxMegabytes(field) } };
    }
    return null;
}

/**
 * The file that the form shows for a field: a new upload, else the existing
 * file unless it was removed.
 */
export function grueneFilePreview(state: GrueneFileState | null | undefined): GrueneFilePreview | null {
    if (state?.upload) {
        return { src: state.upload.dataUrl, name: state.upload.filename };
    }
    if (state?.existing && !state.removed) {
        return {
            src: state.existing.url,
            name: state.existing.mediafile?.filename || state.existing.getTitle()
        };
    }
    return null;
}

/**
 * True if a required field has no content.
 */
export function grueneIsMissing(
    field: GrueneApplicationField,
    text: string | null | undefined,
    file: GrueneFileState | null | undefined
): boolean {
    if (!field.required) {
        return false;
    }
    if (grueneIsFileField(field)) {
        return !grueneFilePreview(file);
    }
    return grueneIsEmptyText(text, field.type);
}

/**
 * The payload to save an application: all texts, and the files that were
 * replaced (object) or removed (null). Files that did not change are not sent.
 * meetingUserId only if an election manager saves the application of someone
 * else.
 */
export function grueneApplicationPayload(
    assignmentId: Id,
    meetingUserId: Id | null | undefined,
    fields: GrueneApplicationField[],
    texts: Record<string, string | null | undefined>,
    files: Record<string, GrueneFileState>
): GrueneApplicationPayload {
    const payload: GrueneApplicationPayload = { assignment_id: assignmentId, application: {}, files: {} };
    if (meetingUserId) {
        payload.meeting_user_id = meetingUserId;
    }
    for (const field of fields) {
        if (grueneIsFileField(field)) {
            const state = files[field.key];
            if (state?.upload) {
                payload.files[field.key] = { filename: state.upload.filename, file: state.upload.file };
            } else if (state?.removed && state.existing) {
                payload.files[field.key] = null;
            }
        } else {
            payload.application[field.key] = texts[field.key] ?? ``;
        }
    }
    return payload;
}

// GRUENE: Eigene Seiten (Wunsch 5)
import { TextFieldModule } from '@angular/cdk/text-field';
import { ChangeDetectionStrategy, Component, inject, OnInit } from '@angular/core';
import { FormControl, FormsModule, ReactiveFormsModule } from '@angular/forms';
import { MatButtonModule } from '@angular/material/button';
import { MatButtonToggleModule } from '@angular/material/button-toggle';
import { MatCardModule } from '@angular/material/card';
import { MatCheckboxModule } from '@angular/material/checkbox';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatIconModule } from '@angular/material/icon';
import { MatInputModule } from '@angular/material/input';
import { MatMenuModule } from '@angular/material/menu';
import { MatSelectModule } from '@angular/material/select';
import { MatTooltipModule } from '@angular/material/tooltip';
import { ActivatedRoute } from '@angular/router';
import { Id } from '@app/domain/definitions/key-types';
import { Permission } from '@app/domain/definitions/permission';
import {
    GrueneCustomPageBlock,
    GrueneCustomPageBlockType,
    GrueneGallerySize
} from '@app/domain/models/gruene-custom-pages/gruene-custom-page';
import { GroupRepositoryService } from '@app/gateways/repositories/groups/group-repository.service';
import {
    GrueneCustomPagePayload,
    GrueneCustomPageRepositoryService
} from '@app/gateways/repositories/gruene-custom-pages/gruene-custom-page-repository.service';
import { MeetingMediafileRepositoryService } from '@app/gateways/repositories/meeting-mediafile/meeting-mediafile-repository.service';
import { BaseMeetingComponent } from '@app/site/pages/meetings/base/base-meeting.component';
import { OperatorService } from '@app/site/services/operator.service';
import { EditorModule } from '@app/ui/modules/editor';
import { HeadBarModule } from '@app/ui/modules/head-bar';
import { TranslatePipe } from '@ngx-translate/core';
import { combineLatest, filter, take } from 'rxjs';

import { ViewMeetingMediafile } from '../../../mediafiles/view-models/view-meeting-mediafile';
import { ViewGroup } from '../../../participants/modules/groups/view-models/view-group';
import {
    GRUENE_BLOCK_TYPES,
    GRUENE_GALLERY_SIZES,
    GRUENE_MAX_CAPTION_LENGTH,
    GRUENE_MAX_HEIGHT,
    GRUENE_MAX_IFRAME_TITLE_LENGTH,
    GRUENE_MAX_URL_LENGTH,
    GRUENE_MIN_HEIGHT,
    GRUENE_PAGE_DEFAULT_ICON,
    GRUENE_PAGE_ICONS,
    grueneCleanBlocks,
    GrueneDraftBlock,
    grueneDraftBlocks,
    GrueneDraftGalleryItem,
    grueneExternalUrl,
    grueneFileKind,
    grueneFindBlockProblem,
    grueneMenuIcon,
    grueneMove,
    grueneNewBlock,
    grueneSortPages
} from '../../gruene-custom-page-logic';
import { GRUENE_CUSTOM_PAGE_FILES_SUBSCRIPTION } from '../../gruene-custom-pages.subscription';
import { GrueneCustomPageBlocksComponent } from '../gruene-custom-page-blocks/gruene-custom-page-blocks.component';

type DraftOf<T extends GrueneCustomPageBlockType> = Extract<GrueneDraftBlock, { type: T }>;

const BLOCK_LABELS: Record<GrueneCustomPageBlockType, string> = {
    text: `Text`,
    media: `File`,
    gallery: `Picture gallery`,
    html: `HTML code`,
    iframe: `Embedded web page`
};

const BLOCK_ICONS: Record<GrueneCustomPageBlockType, string> = {
    text: `notes`,
    media: `perm_media`,
    gallery: `collections`,
    html: `code`,
    iframe: `web`
};

const SIZE_LABELS: Record<GrueneGallerySize, string> = {
    small: `Small pictures`,
    medium: `Medium pictures`,
    large: `Large pictures`
};

/**
 * Creates and edits a custom page: title, menu icon, groups, publication
 * and the blocks. The backend checks everything again.
 */
@Component({
    selector: `os-gruene-custom-page-editor`,
    templateUrl: `./gruene-custom-page-editor.component.html`,
    styleUrls: [`./gruene-custom-page-editor.component.scss`],
    changeDetection: ChangeDetectionStrategy.Eager,
    imports: [
        EditorModule,
        FormsModule,
        HeadBarModule,
        MatButtonModule,
        MatButtonToggleModule,
        MatCardModule,
        MatCheckboxModule,
        MatFormFieldModule,
        MatIconModule,
        MatInputModule,
        MatMenuModule,
        MatSelectModule,
        MatTooltipModule,
        ReactiveFormsModule,
        TextFieldModule,
        TranslatePipe,
        GrueneCustomPageBlocksComponent
    ]
})
export class GrueneCustomPageEditorComponent extends BaseMeetingComponent implements OnInit {
    public readonly icons = GRUENE_PAGE_ICONS;
    public readonly defaultIcon = GRUENE_PAGE_DEFAULT_ICON;
    public readonly blockTypes = GRUENE_BLOCK_TYPES;
    public readonly gallerySizes = GRUENE_GALLERY_SIZES;
    public readonly minHeight = GRUENE_MIN_HEIGHT;
    public readonly maxHeight = GRUENE_MAX_HEIGHT;
    public readonly maxCaptionLength = GRUENE_MAX_CAPTION_LENGTH;
    public readonly maxIframeTitleLength = GRUENE_MAX_IFRAME_TITLE_LENGTH;
    public readonly maxUrlLength = GRUENE_MAX_URL_LENGTH;

    public pageId: Id | null = null;
    public title = ``;
    public icon = ``;
    public published = false;
    public groupIds: Id[] = [];
    public blocks: GrueneDraftBlock[] = [];
    /** Ä3 (Weiterentwicklungen II): a page with content or a link to another website. */
    public kind: `content` | `link` = `content`;
    public externalUrl = ``;

    public mode: `edit` | `preview` = `edit`;
    public previewBlocks: GrueneCustomPageBlock[] = [];

    public groups: ViewGroup[] = [];
    public files: ViewMeetingMediafile[] = [];
    public images: ViewMeetingMediafile[] = [];

    /**
     * True as soon as an existing page is in the form.
     */
    public loaded = false;

    /**
     * True as soon as the files are loaded, so that a missing file is not
     * reported too early.
     */
    public filesLoaded = false;

    public get isNew(): boolean {
        return !this.pageId;
    }

    public get canManage(): boolean {
        return this.operator.hasPerms(Permission.grueneCustomPageCanManage);
    }

    public get canSave(): boolean {
        return (
            this.canManage &&
            !!this.title.trim() &&
            (this.isNew || this.loaded) &&
            (this.kind === `content` || this.urlValid)
        );
    }

    /** Ä3: The address of the link is an absolute http or https address. */
    public get urlValid(): boolean {
        return !!grueneExternalUrl({ external_url: this.externalUrl });
    }

    public readonly saveAction = (): Promise<void> => this.save();

    private route = inject(ActivatedRoute);
    private repo = inject(GrueneCustomPageRepositoryService);
    private groupRepo = inject(GroupRepositoryService);
    private fileRepo = inject(MeetingMediafileRepositoryService);
    private operator = inject(OperatorService);

    private textControls = new WeakMap<GrueneDraftBlock, FormControl<string>>();

    public ngOnInit(): void {
        const id = Number(this.route.snapshot.paramMap.get(`id`));
        this.pageId = id || null;
        super.setTitle(this.isNew ? `New custom page` : `Edit custom page`);

        if (this.pageId) {
            this.subscriptions.push(
                this.repo
                    .getViewModelObservable(this.pageId)
                    .pipe(
                        filter(page => !!page),
                        take(1)
                    )
                    .subscribe(page => {
                        this.title = page!.title ?? ``;
                        this.icon = page!.icon ?? ``;
                        this.published = !!page!.published;
                        this.groupIds = [...(page!.group_ids ?? [])];
                        this.blocks = grueneDraftBlocks(page!.content);
                        this.externalUrl = page!.external_url ?? ``;
                        this.kind = this.externalUrl ? `link` : `content`;
                        this.loaded = true;
                    })
            );
        }

        this.subscriptions.push(
            combineLatest([
                this.groupRepo.getViewModelListObservable(),
                this.activeMeetingIdService.meetingIdObservable
            ]).subscribe(([groups, meetingId]) => {
                this.groups = grueneSortPages(groups.filter(group => group.meeting_id === meetingId));
            }),
            combineLatest([
                this.fileRepo.getViewModelListObservable(),
                this.activeMeetingIdService.meetingIdObservable
            ]).subscribe(([files, meetingId]) => {
                this.files = files
                    .filter(file => file.meeting_id === meetingId && file.mediafile && !file.mediafile.is_directory)
                    .sort((a, b) => (a.title ?? ``).localeCompare(b.title ?? ``));
                this.images = this.files.filter(file => grueneFileKind(file.mediafile?.mimetype) === `image`);
            })
        );
        this.modelRequestService
            .waitSubscriptionReady(GRUENE_CUSTOM_PAGE_FILES_SUBSCRIPTION)
            .then(() => (this.filesLoaded = true))
            .catch(() => null);
    }

    /**
     * False for a file that was deleted after it was put on the page.
     */
    public hasFile(id: Id | null): boolean {
        return !id || !this.filesLoaded || this.files.some(file => file.id === id);
    }

    /**
     * For the selected file: the options show an icon, whose name would
     * otherwise appear as text in the field.
     */
    public fileById(id: Id | null): ViewMeetingMediafile | undefined {
        return this.files.find(file => file.id === id);
    }

    public menuIcon(icon: string): string {
        return grueneMenuIcon(icon);
    }

    public blockLabel(type: GrueneCustomPageBlockType): string {
        return BLOCK_LABELS[type];
    }

    public blockIcon(type: GrueneCustomPageBlockType): string {
        return BLOCK_ICONS[type];
    }

    public sizeLabel(size: GrueneGallerySize): string {
        return SIZE_LABELS[size];
    }

    public asMedia(block: GrueneDraftBlock): DraftOf<`media`> {
        return block as DraftOf<`media`>;
    }

    public asGallery(block: GrueneDraftBlock): DraftOf<`gallery`> {
        return block as DraftOf<`gallery`>;
    }

    public asHtml(block: GrueneDraftBlock): DraftOf<`html`> {
        return block as DraftOf<`html`>;
    }

    public asIframe(block: GrueneDraftBlock): DraftOf<`iframe`> {
        return block as DraftOf<`iframe`>;
    }

    /**
     * The form control of the editor of a text block.
     */
    public textControl(block: GrueneDraftBlock): FormControl<string> {
        let control = this.textControls.get(block);
        if (!control) {
            control = new FormControl<string>((block as DraftOf<`text`>).text ?? ``, { nonNullable: true });
            this.textControls.set(block, control);
        }
        return control;
    }

    public addBlock(type: GrueneCustomPageBlockType): void {
        const block = grueneNewBlock(type);
        if (block.type === `gallery`) {
            block.items.push({ meeting_mediafile_id: null, caption: ``, url: `` });
        }
        this.blocks = [...this.blocks, block];
    }

    public moveBlock(from: number, to: number): void {
        this.blocks = grueneMove(this.blocks, from, to);
    }

    public removeBlock(index: number): void {
        this.blocks = this.blocks.filter((_, blockIndex) => blockIndex !== index);
    }

    public addItem(gallery: DraftOf<`gallery`>): void {
        gallery.items = [...gallery.items, { meeting_mediafile_id: null, caption: ``, url: `` }];
    }

    public moveItem(gallery: DraftOf<`gallery`>, from: number, to: number): void {
        gallery.items = grueneMove<GrueneDraftGalleryItem>(gallery.items, from, to);
    }

    public removeItem(gallery: DraftOf<`gallery`>, index: number): void {
        gallery.items = gallery.items.filter((_, itemIndex) => itemIndex !== index);
    }

    public setMode(mode: `edit` | `preview`): void {
        if (mode === `preview`) {
            this.previewBlocks = grueneCleanBlocks(this.collectBlocks());
        }
        this.mode = mode;
    }

    public cancel(): void {
        if (this.pageId) {
            this.router.navigate([this.activeMeetingId, `custom-pages`, this.pageId]);
        } else {
            this.router.navigate([this.activeMeetingId, `custom-pages`]);
        }
    }

    private collectBlocks(): GrueneDraftBlock[] {
        return this.blocks.map(block =>
            block.type === `text` ? { ...block, text: this.textControl(block).value ?? `` } : block
        );
    }

    private async save(): Promise<void> {
        const title = this.title.trim();
        if (!title) {
            this.raiseError(this.translate.instant(`A page needs a title.`));
            return;
        }
        const settings: GrueneCustomPagePayload = {
            title,
            icon: this.icon || ``,
            published: this.published,
            group_ids: this.groupIds
        };
        let payload: GrueneCustomPagePayload;
        if (this.kind === `link`) {
            // Ä3: The blocks stay as they are, the page is a link.
            const url = grueneExternalUrl({ external_url: this.externalUrl });
            if (!url) {
                this.raiseError(this.translate.instant(`The address must start with http:// or https://.`));
                return;
            }
            payload = { ...settings, external_url: url };
        } else {
            const blocks = this.collectBlocks();
            const problem = grueneFindBlockProblem(blocks);
            if (problem) {
                this.raiseError(this.translate.instant(problem.message, problem.params));
                return;
            }
            payload = { ...settings, content: grueneCleanBlocks(blocks), external_url: `` };
        }
        try {
            let id = this.pageId;
            if (id) {
                await this.repo.update(id, payload);
            } else {
                id = (await this.repo.create(payload)).id;
            }
            this.router.navigate([this.activeMeetingId, `custom-pages`, id]);
        } catch (e) {
            this.raiseError(e);
        }
    }
}

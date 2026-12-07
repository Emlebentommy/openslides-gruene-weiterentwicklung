// GRUENE: Eigene Seiten (Wunsch 5)
import { ChangeDetectionStrategy, Component, inject, input, ViewEncapsulation } from '@angular/core';
import { MatIconModule } from '@angular/material/icon';
import { Id } from '@app/domain/definitions/key-types';
import {
    GrueneCustomPageBlock,
    GrueneGalleryBlock,
    GrueneGallerySize,
    GrueneHtmlBlock,
    GrueneIframeBlock,
    GrueneMediaBlock,
    GrueneTextBlock
} from '@app/domain/models/gruene-custom-pages/gruene-custom-page';
import { MeetingMediafileRepositoryService } from '@app/gateways/repositories/meeting-mediafile/meeting-mediafile-repository.service';
import { PipesModule } from '@app/ui/pipes';
import { TranslatePipe } from '@ngx-translate/core';

import { ViewMeetingMediafile } from '../../../mediafiles/view-models/view-meeting-mediafile';
import {
    GRUENE_DEFAULT_IFRAME_HEIGHT,
    GRUENE_GALLERY_MIN_WIDTH,
    grueneClampHeight,
    GrueneFileKind,
    grueneFileKind,
    grueneIsForeignOrigin
} from '../../gruene-custom-page-logic';
import { GrueneCustomPageHtmlFrameComponent } from '../gruene-custom-page-html-frame/gruene-custom-page-html-frame.component';
import { GrueneCustomPagePdfComponent } from '../gruene-custom-page-pdf/gruene-custom-page-pdf.component';

/**
 * Shows the blocks of a custom page. Used by the page itself and by the
 * preview in the editor.
 */
@Component({
    selector: `os-gruene-custom-page-blocks`,
    templateUrl: `./gruene-custom-page-blocks.component.html`,
    styleUrls: [`./gruene-custom-page-blocks.component.scss`],
    encapsulation: ViewEncapsulation.None,
    changeDetection: ChangeDetectionStrategy.Eager,
    imports: [
        MatIconModule,
        PipesModule,
        TranslatePipe,
        GrueneCustomPageHtmlFrameComponent,
        GrueneCustomPagePdfComponent
    ]
})
export class GrueneCustomPageBlocksComponent {
    public readonly blocks = input<GrueneCustomPageBlock[] | null | undefined>([]);

    private readonly fileRepo = inject(MeetingMediafileRepositoryService);
    private readonly ownOrigin = window.location.origin;

    public getFile(id: Id | null | undefined): ViewMeetingMediafile | null {
        if (!id) {
            return null;
        }
        const file = this.fileRepo.getViewModel(id);
        return file?.mediafile && !file.mediafile.is_directory ? file : null;
    }

    public kind(file: ViewMeetingMediafile): GrueneFileKind {
        return grueneFileKind(file.mediafile?.mimetype);
    }

    public fileName(file: ViewMeetingMediafile): string {
        return file.mediafile?.filename || file.mediafile?.title || ``;
    }

    public galleryColumns(size: GrueneGallerySize): string {
        return `repeat(auto-fill, minmax(${GRUENE_GALLERY_MIN_WIDTH[size] ?? GRUENE_GALLERY_MIN_WIDTH.medium}px, 1fr))`;
    }

    public isForeign(url: string): boolean {
        return grueneIsForeignOrigin(url, this.ownOrigin);
    }

    public iframeHeight(block: GrueneIframeBlock): number {
        return grueneClampHeight(block.height) ?? GRUENE_DEFAULT_IFRAME_HEIGHT;
    }

    public asText(block: GrueneCustomPageBlock): GrueneTextBlock {
        return block as GrueneTextBlock;
    }

    public asMedia(block: GrueneCustomPageBlock): GrueneMediaBlock {
        return block as GrueneMediaBlock;
    }

    public asGallery(block: GrueneCustomPageBlock): GrueneGalleryBlock {
        return block as GrueneGalleryBlock;
    }

    public asHtml(block: GrueneCustomPageBlock): GrueneHtmlBlock {
        return block as GrueneHtmlBlock;
    }

    public asIframe(block: GrueneCustomPageBlock): GrueneIframeBlock {
        return block as GrueneIframeBlock;
    }
}

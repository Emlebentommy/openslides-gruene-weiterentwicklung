// GRUENE: Eigene Seiten (Wunsch 5)
import { ChangeDetectionStrategy, Component, effect, input, OnDestroy, signal, untracked } from '@angular/core';
import { MatIconModule } from '@angular/material/icon';
import { PipesModule } from '@app/ui/pipes';
import { TranslatePipe } from '@ngx-translate/core';

/**
 * Shows a PDF on a page. The media service sends files as downloads
 * (Content-Disposition: attachment), so the PDF is loaded as a blob and shown
 * through an object URL. Browsers without a PDF viewer (most phones) get the
 * link only.
 */
@Component({
    selector: `os-gruene-custom-page-pdf`,
    template: `
        @if (objectUrl(); as src) {
            <iframe class="gruene-pdf-frame" [src]="src | trust: 'resourceUrl'" [title]="title()"></iframe>
        } @else if (failed()) {
            <p class="gruene-pdf-hint">{{ 'The file could not be loaded.' | translate }}</p>
        }
        <a class="gruene-file-link" target="_blank" [attr.download]="filename() || null" [href]="url()">
            <mat-icon>picture_as_pdf</mat-icon>
            <span>{{ title() }}</span>
        </a>
    `,
    styles: [
        `
            :host {
                display: block;
            }
            .gruene-pdf-frame {
                display: block;
                width: 100%;
                height: 80vh;
                max-height: 1100px;
                min-height: 400px;
                border: 0;
                margin-bottom: 8px;
            }
            .gruene-file-link {
                display: inline-flex;
                align-items: center;
                gap: 6px;
            }
        `
    ],
    changeDetection: ChangeDetectionStrategy.OnPush,
    imports: [MatIconModule, PipesModule, TranslatePipe]
})
export class GrueneCustomPagePdfComponent implements OnDestroy {
    public readonly url = input.required<string>();
    public readonly title = input(``);
    public readonly filename = input(``);

    public readonly objectUrl = signal<string | null>(null);
    public readonly failed = signal(false);

    private readonly canShowPdf = typeof navigator !== `undefined` && navigator.pdfViewerEnabled !== false;
    private loadCount = 0;

    public constructor() {
        effect(() => {
            const url = this.url();
            untracked(() => this.load(url));
        });
    }

    public ngOnDestroy(): void {
        this.loadCount++;
        this.revoke();
    }

    private async load(url: string): Promise<void> {
        const count = ++this.loadCount;
        this.revoke();
        this.failed.set(false);
        if (!this.canShowPdf || !url) {
            return;
        }
        try {
            const response = await fetch(url, { credentials: `same-origin` });
            if (!response.ok) {
                throw new Error(`${response.status}`);
            }
            const blob = new Blob([await response.blob()], { type: `application/pdf` });
            if (count === this.loadCount) {
                this.objectUrl.set(URL.createObjectURL(blob));
            }
        } catch {
            if (count === this.loadCount) {
                this.failed.set(true);
            }
        }
    }

    private revoke(): void {
        const objectUrl = this.objectUrl();
        if (objectUrl) {
            URL.revokeObjectURL(objectUrl);
            this.objectUrl.set(null);
        }
    }
}

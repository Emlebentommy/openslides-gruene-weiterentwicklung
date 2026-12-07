// GRUENE: Eigene Seiten (Wunsch 5)
import {
    afterNextRender,
    ChangeDetectionStrategy,
    Component,
    computed,
    ElementRef,
    inject,
    input,
    signal,
    viewChild
} from '@angular/core';
import { PipesModule } from '@app/ui/pipes';
import { TranslatePipe } from '@ngx-translate/core';

import {
    GRUENE_FRAME_HEIGHT_MESSAGE,
    grueneBuildHtmlSrcdoc,
    grueneClampHeight,
    GrueneSrcdocStyle
} from '../../gruene-custom-page-logic';

let grueneFrameCounter = 0;

/**
 * Shows the code of an HTML block. The iframe has no allow-same-origin, so the
 * code runs in its own origin and cannot reach OpenSlides or the login of the
 * participant. Without a fixed height the iframe takes the height that the
 * code reports (grueneBuildHtmlSrcdoc).
 */
@Component({
    selector: `os-gruene-custom-page-html-frame`,
    template: `
        @if (srcdoc(); as doc) {
            <iframe
                #frame
                class="gruene-html-frame"
                sandbox="allow-scripts allow-forms allow-popups allow-popups-to-escape-sandbox"
                [srcdoc]="doc | trust: 'html'"
                [style.height.px]="height()"
                [title]="'Embedded content' | translate"
            ></iframe>
        }
    `,
    styles: [
        `
            :host {
                display: block;
            }
            .gruene-html-frame {
                display: block;
                width: 100%;
                border: 0;
            }
        `
    ],
    host: { '(window:message)': `onMessage($event)` },
    changeDetection: ChangeDetectionStrategy.OnPush,
    imports: [PipesModule, TranslatePipe]
})
export class GrueneCustomPageHtmlFrameComponent {
    public readonly code = input.required<string>();
    public readonly fixedHeight = input<number | null | undefined>(null);

    public readonly height = computed(() => grueneClampHeight(this.fixedHeight()) ?? this.autoHeight());
    public readonly srcdoc = computed(() => {
        const style = this.style();
        return style ? grueneBuildHtmlSrcdoc(this.code() ?? ``, this.frameId, style) : null;
    });

    private readonly frame = viewChild<ElementRef<HTMLIFrameElement>>(`frame`);
    private readonly host = inject<ElementRef<HTMLElement>>(ElementRef);
    private readonly frameId = `gruene-frame-${++grueneFrameCounter}`;
    private readonly autoHeight = signal(150);
    private readonly style = signal<GrueneSrcdocStyle | null>(null);

    public constructor() {
        // The code gets the text color and font of the page, also in the dark theme.
        afterNextRender(() => {
            const computedStyle = getComputedStyle(this.host.nativeElement);
            this.style.set({ color: computedStyle.color, fontFamily: computedStyle.fontFamily });
        });
    }

    public onMessage(event: MessageEvent): void {
        const frame = this.frame()?.nativeElement;
        if (!frame || event.source !== frame.contentWindow) {
            return;
        }
        const data = event.data;
        if (!data || data.type !== GRUENE_FRAME_HEIGHT_MESSAGE || data.id !== this.frameId) {
            return;
        }
        const height = grueneClampHeight(data.height);
        if (height !== null) {
            this.autoHeight.set(height);
        }
    }
}

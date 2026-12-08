// GRUENE: Gegenüberstellung im Autopilot (Änderungswunsch Ä1)
import { grueneComparisonSideOf } from './gruene-autopilot-compare';

describe(`grueneComparisonSideOf`, () => {
    /** A comparison like the projector service renders it, inside a shadow root. */
    function createComparison(): { host: HTMLElement; left: HTMLElement; right: HTMLElement } {
        const host = document.createElement(`div`);
        const root = host.attachShadow({ mode: `open` });
        root.innerHTML = `
            <div class="gruene-comparison">
                <div class="gruene-comparison-column" data-side="left" data-motion-id="1"><p class="l">A</p></div>
                <div class="gruene-comparison-column" data-side="right" data-motion-id="2"><p class="r">B</p></div>
            </div>`;
        document.body.appendChild(host);
        return {
            host,
            left: root.querySelector(`.l`) as HTMLElement,
            right: root.querySelector(`.r`) as HTMLElement
        };
    }

    /** The composed path of a click on the element, as the autopilot sees it. */
    function clickPath(element: HTMLElement, listenOn: HTMLElement): EventTarget[] {
        let path: EventTarget[] = [];
        const listener = (event: Event): void => {
            path = event.composedPath();
        };
        listenOn.addEventListener(`click`, listener);
        element.dispatchEvent(new MouseEvent(`click`, { bubbles: true, composed: true }));
        listenOn.removeEventListener(`click`, listener);
        return path;
    }

    it(`finds the clicked side through the shadow root`, () => {
        const { host, left, right } = createComparison();
        expect(grueneComparisonSideOf(clickPath(right, host))).toBe(`right`);
        expect(grueneComparisonSideOf(clickPath(left, host))).toBe(`left`);
        host.remove();
    });

    it(`returns null outside of a comparison`, () => {
        const element = document.createElement(`p`);
        document.body.appendChild(element);
        expect(grueneComparisonSideOf(clickPath(element, element))).toBeNull();
        expect(grueneComparisonSideOf([])).toBeNull();
        element.remove();
    });
});

import { MarkdownView } from './MarkdownView';
import { Overlay } from './Overlay';

/** Long Markdown documents (hypothesis / methodology) open as their own reader. */
export function DocumentSheet({
  open,
  onClose,
  title,
  relativePath,
  eyebrow = 'Document',
}: {
  open: boolean;
  onClose: () => void;
  title: string;
  relativePath: string;
  eyebrow?: string;
}) {
  return (
    <Overlay open={open} onClose={onClose} label={title} className="doc-sheet">
      <div className="sheet__head">
        <div>
          <p className="sheet__eyebrow">{eyebrow}</p>
          <h2 className="sheet__title">{title}</h2>
        </div>
        <button className="overlay__close" type="button" onClick={onClose} aria-label="닫기">
          <span aria-hidden="true">×</span>
        </button>
      </div>
      <div className="sheet__body sheet__body--doc">
        <MarkdownView relativePath={relativePath} />
      </div>
    </Overlay>
  );
}

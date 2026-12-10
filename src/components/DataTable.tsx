import { useEffect, useMemo, useState, type ReactNode } from 'react';
import { boundedPageSize, pageInfo, pageSlice } from '../lib/pagination';

export interface Column<T> {
  key: string;
  header: ReactNode;
  render: (row: T, index: number) => ReactNode;
  align?: 'left' | 'right' | 'center';
  width?: string;
  className?: string;
}

/**
 * Table with the shared page contract (WP-05): at most ten rows per page,
 * `1–10 of 37   ‹ 1 / 4 ›`, and a page reset whenever the row set changes.
 */
export function DataTable<T>({
  columns,
  rows,
  getRowKey,
  pageSize = 10,
  caption,
  emptyState,
  className = '',
}: {
  columns: Array<Column<T>>;
  rows: T[];
  getRowKey: (row: T, index: number) => string;
  pageSize?: number;
  caption?: string;
  emptyState?: ReactNode;
  className?: string;
}) {
  const size = boundedPageSize(pageSize);
  const [page, setPage] = useState(0);
  const info = pageInfo(rows.length, page, size);

  useEffect(() => {
    setPage(0);
  }, [rows.length, size]);

  const visible = useMemo(() => pageSlice(rows, info.page, size), [rows, info.page, size]);

  if (rows.length === 0) {
    return <div className={`table-wrap ${className}`}>{emptyState ?? <p className="table-empty">데이터가 없습니다.</p>}</div>;
  }

  return (
    <div className={`table-wrap ${className}`}>
      <div className="table-scroll">
        <table className="data-table" data-hf02-collection="table" data-page-size={size}>
          {caption && <caption className="visually-hidden">{caption}</caption>}
          <thead>
            <tr>
              {columns.map((column) => (
                <th
                  key={column.key}
                  scope="col"
                  style={column.width ? { width: column.width } : undefined}
                  className={column.align ? `is-${column.align}` : undefined}
                >
                  {column.header}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {visible.map((row, index) => (
              <tr key={getRowKey(row, index)} data-hf02-item data-id={getRowKey(row, index)}>
                {columns.map((column) => (
                  <td key={column.key} className={[column.align ? `is-${column.align}` : '', column.className ?? ''].join(' ').trim()}>
                    {column.render(row, index)}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {info.pages > 1 && (
        <nav
          className="table-pagination pagination"
          aria-label="Table pages"
          data-hf02-pagination
          data-page={info.page}
          data-pages={info.pages}
          data-total={info.total}
          data-page-size={info.size}
        >
          <span className="pagination__range">{info.label}</span>
          <span className="pagination__controls">
            <button
              type="button"
              className="pagination__step"
              onClick={() => setPage(Math.max(0, info.page - 1))}
              disabled={info.page === 0}
              aria-label="Previous page"
            >
              ‹
            </button>
            <span className="pagination__page">
              {info.page + 1} / {info.pages}
            </span>
            <button
              type="button"
              className="pagination__step"
              onClick={() => setPage(Math.min(info.pages - 1, info.page + 1))}
              disabled={info.page >= info.pages - 1}
              aria-label="Next page"
            >
              ›
            </button>
          </span>
        </nav>
      )}
    </div>
  );
}

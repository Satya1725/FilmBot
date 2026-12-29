import { Fragment } from "react";
import { Link, useLocation } from "react-router-dom";

export type Crumb = {
  label: string;
  /** Omit href on the last item to render it as plain (non-clickable) text. */
  href?: string;
};

type BreadcrumbProps = {
  items?: Crumb[];
  homeLabel?: string;
};

function titleCase(segment: string) {
  return decodeURIComponent(segment)
    .replace(/-/g, " ")
    .replace(/\b\w/g, (c) => c.toUpperCase());
}

function useAutoCrumbs(homeLabel: string): Crumb[] {
  const { pathname } = useLocation();
  const parts = pathname.split("/").filter(Boolean);

  const crumbs: Crumb[] = [{ label: homeLabel, href: "/" }];
  let acc = "";
  parts.forEach((part, i) => {
    acc += `/${part}`;
    const isLast = i === parts.length - 1;
    crumbs.push({ label: titleCase(part), href: isLast ? undefined : acc });
  });
  return crumbs;
}

export default function Breadcrumb({ items, homeLabel = "Home" }: BreadcrumbProps) {
  const autoCrumbs = useAutoCrumbs(homeLabel);
  const crumbs = items && items.length ? items : autoCrumbs;

  if (crumbs.length <= 1) return null;

  return (
    <nav className="mb-4 animate-fade-in" aria-label="Breadcrumb">
      <ol className="m-0 flex list-none flex-wrap items-center gap-1.5 p-0">
        {crumbs.map((crumb, i) => {
          const isLast = i === crumbs.length - 1;
          return (
            <Fragment key={`${crumb.label}-${i}`}>
              <li
                className={`flex max-w-[140px] items-center truncate text-[13.5px] font-medium sm:max-w-[240px] ${
                  isLast ? "font-semibold text-white/90" : "text-white/55"
                }`}
              >
                {crumb.href && !isLast ? (
                  <Link
                    to={crumb.href}
                    className="truncate border-b border-transparent text-white/55 no-underline transition-colors duration-200 hover:border-gold/50 hover:text-gold focus-visible:rounded focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-gold"
                  >
                    {crumb.label}
                  </Link>
                ) : (
                  <span aria-current={isLast ? "page" : undefined} className="truncate">
                    {crumb.label}
                  </span>
                )}
              </li>
              {!isLast && (
                <li className="flex items-center text-white/25" aria-hidden="true">
                  <svg viewBox="0 0 24 24" width="14" height="14">
                    <path
                      d="M9 6l6 6-6 6"
                      fill="none"
                      stroke="currentColor"
                      strokeWidth="2"
                      strokeLinecap="round"
                      strokeLinejoin="round"
                    />
                  </svg>
                </li>
              )}
            </Fragment>
          );
        })}
      </ol>
    </nav>
  );
}

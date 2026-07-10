import { Fragment } from "react";
import { Link, useLocation } from "react-router-dom";
import "../styles/breadcrumb.css";

export type Crumb = {
  label: string;
  /** Omit href on the last item to render it as plain (non-clickable) text. */
  href?: string;
};

type BreadcrumbProps = {
  /**
   * Pass explicit crumbs when the URL doesn't map cleanly to readable labels
   * (e.g. a movie details page: [{label:"Home",href:"/"},{label:"Movie Details",href:"/movie-details"},{label:"Saaho"}]).
   * If omitted, the trail is auto-built from the current path segments.
   */
  items?: Crumb[];
  /** Label for the very first (home) crumb when auto-building. Default: "Home". */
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
    <nav className="fb-breadcrumb" aria-label="Breadcrumb">
      <ol>
        {crumbs.map((crumb, i) => {
          const isLast = i === crumbs.length - 1;
          return (
            <Fragment key={`${crumb.label}-${i}`}>
              <li className={isLast ? "fb-crumb fb-crumb--current" : "fb-crumb"}>
                {crumb.href && !isLast ? (
                  <Link to={crumb.href}>{crumb.label}</Link>
                ) : (
                  <span aria-current={isLast ? "page" : undefined}>{crumb.label}</span>
                )}
              </li>
              {!isLast && (
                <li className="fb-crumb-sep" aria-hidden="true">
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
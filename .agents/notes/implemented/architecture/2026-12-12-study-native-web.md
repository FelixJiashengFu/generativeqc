# Keep study deployment distinct from the native package

Status: implemented
Date: 2026-12-12

## Problem

A table of H₂ energies cannot answer questions about new geometries. The
original web example already implements an extensive browser engine, while
upstream documentation and publication workflows have their own destinations.

## Decision

Build the original worker in a read-only job. Use a single-threaded Emscripten
4.0.21 build on GitHub Pages so no cross-origin isolation middleware is needed.
Compress with the repository's own packaging tool. Include the matching license
files. Verify the compressed digest, paired JavaScript, decoded size and stream
end before assembling the site. Only load the worker on an explicit calculation
or entry into the native editor.

The study build adds presentation hooks to the distributed copy of the editor,
with guarded anchors in learning/bundle.py. The source checkout, worker and
scientific request implementation stay unchanged. A separate compiler build
runs both notebooks in fresh Linux CPU kernels. A missing or reordered cell
invalidates the recorded output. Neither notebook outputs nor cached binaries
enter version control.

## Alternatives and boundaries

Loading another site's build would couple the lessons to an unpinned revision.
A browser-only rewrite of the general engine would fork the numerical code.
Here the independent Rust example is limited to H₂. The general scans use
the existing native worker, consistently passing angstrom coordinates.

Free editing uses the browser's own local storage. Guided examples ignore the
free editor draft and never persist a replacement. The bounded results table
lasts only for the page lifetime. Calculations require no API keys.

## Evidence

The study workflow tests the Rust CLI on three operating systems, validates
correlated energies and forces, executes the notebooks, requalifies archived
benchmark processes and exercises the final browser bundle before granting
the separate deploy job Pages write access. Revisit the guarded editor hooks
on upstream UI changes, and the choice of the single-threaded variant if the
target host gains appropriate isolation headers.

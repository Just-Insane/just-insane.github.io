# Homelab.blog

GitHub Pages builds the root of `master` using Jekyll. Do not commit generated pages. Review branches are for previews. Merging to master deploys the site.

## Publishing a post

1. Write Markdown in `_drafts`. Retain the approved body and assets when promoting to `_posts/YYYY-MM-DD-slug.md`. Use the actual release time with the Toronto offset for that date. Keep categories stable because they are part of the URL.
2. Add a title, a concise description or excerpt, categories and an explicit date. A standalone post needs no template edit. The newest published post drives the homepage. Archive, full-text search, feed and sitemap are generated. Do not change an existing permalink, canonical override, original timestamp or Atom identity during a refresh.
3. For custom artwork, set `feature_image` to a local path under `/assets/images/` and `feature_alt` to meaningful text. The fallback is a text feature. Use `related_slug` for a published next read. Existing presentation overrides live in `_data/features.yml` and `_data/related.yml`. Use the filename without date or extension for the slug.
4. To extend a series, add the slug in reading order under `_data/series.yml`. For a new series, add a matching page like `_pages/ansible.md` and use an existing icon from `_includes/icons`. The first three groups are featured. Verify the sequence, both adjacent links and any contextual links in the post bodies.
5. Review the exact proposed revision at phone and desktop widths. Check the actual lead, summary, media, code, tables, links, search and feed. Verify production separately after an approved release.

## Checks

Use Ruby 3.3, Bundler and Python 3.10 or later. Run from the repository root.

```sh
bundle install
JEKYLL_ENV=production bundle exec jekyll build --safe
python3 scripts/check_release.py
```

The check reads the generated site and uses a temporary copy to test draft exclusion, a future date and a synthetic promotion. It makes no remote writes. The pull request workflow runs the same checks without deploying.

For a private preview use the command below. This suppresses indexing, copying public links and the live comments widget. Serve the output at the root of a private host. Do not use this overlay for a public deployment.

```sh
JEKYLL_ENV=production bundle exec jekyll build --safe --config _config.yml,_config.review.yml --destination ../review
```

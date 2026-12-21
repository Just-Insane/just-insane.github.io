source "https://rubygems.org"

gem "github-pages", "232", group: :jekyll_plugins

gem "tzinfo-data"
gem "wdm", "~> 0.1.0" if Gem.win_platform?

# If you have any plugins, put them here!
group :jekyll_plugins do
  gem "jekyll-paginate"
  gem "jekyll-sitemap"
  gem "jekyll-gist"
  gem "jekyll-feed"
  gem "jemoji"
  gem "jekyll-include-cache"
  gem "jekyll-algolia"
end

# Jekyll 3 uses these standard libraries on recent Rubies.
%w[csv webrick base64 bigdecimal ostruct logger observer mutex_m drb].each do |lib|
  gem lib if RUBY_VERSION >= "3.3"
end

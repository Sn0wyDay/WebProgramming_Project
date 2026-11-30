import time
from flask import current_app, g, has_request_context

from .providers import lrclib, musicbrainz, official_artwork
from .providers.http import ProviderError


def search(query, page=1, field='all', artist=''):
    # Reserve part of the search budget for a second provider.
    deadline = getattr(g, 'provider_deadline', None) if has_request_context() else None
    if deadline is not None:
        g.provider_deadline = min(deadline, time.monotonic() + 6)
    try:
        return musicbrainz.search(query, page, field=field, artist=artist)
    except ProviderError as error:
        if error.status < 500:
            raise
        current_app.logger.warning('MusicBrainz catalog search failed: code=%s; using LRCLIB', error.code)
    finally:
        if deadline is not None:
            g.provider_deadline = deadline

    if page != 1:
        raise ProviderError('MusicBrainz에 연결할 수 없어 다음 페이지를 불러오지 못했습니다. 1페이지에서 다시 검색해 주세요.', 'catalog_page_unavailable', 502)
    params = {'track_name': query} if field in ('title', 'combined') else {'q': query}
    if field == 'combined':
        params['artist_name'] = artist
    items = []
    seen = set()
    artist_query = musicbrainz.name_key(query) if field == 'artist' else None
    for row in lrclib.search_rows(params):
        item = lrclib.catalog_item(row)
        if item is None or item['external_id'] in lrclib.REVERSED_TITLE_ARTIST_IDS:
            continue
        if field == 'artist' and (not artist_query or not any(
            artist_query in name for name in lrclib.bilingual_artist_keys(item['artist'])
        )):
            continue
        if item['external_id'] not in seen:
            seen.add(item['external_id'])
            lrclib.client.remember('catalog-track:' + item['external_id'], item)
            cover = official_artwork.find(item, item['album'])
            items.append({**item, **cover} if cover else item)
    return dict(items=items, page=1, pages=int(bool(items)), total=len(items), fallback_provider='lrclib')

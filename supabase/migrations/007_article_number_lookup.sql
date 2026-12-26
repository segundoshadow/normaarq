-- NormaArq · Migración 007: coincidencia exacta por número de artículo.
-- Permite localizar artículos como "52 bis" aunque PostgreSQL no los recupere
-- correctamente mediante el analizador de texto completo en español.

drop function if exists public.search_document_articles(text, text, integer);

create function public.search_document_articles(
  search_query text,
  filter_jurisdiction text default 'Todas',
  max_results integer default 20
)
returns table (
  article_id bigint, document_id uuid, filename text, jurisdiction text,
  municipality text, norm_type text, norm_number text, article_number text,
  article_title text, page_start integer, page_end integer,
  source_locator text, source_url text, content text,
  extraction_status text, verification_status text, rank real
)
language sql stable security invoker set search_path = public
as $$
  with query_parts as (
    select
      regexp_replace(
        lower(regexp_replace(btrim(coalesce(search_query, '')),
          '^(art(iculo|ículo)?\\.?[[:space:]]*)', '', 'i')),
        '[[:space:]]+', ' ', 'g'
      ) as article_key,
      websearch_to_tsquery('spanish', coalesce(search_query, '')) as ts_query
  )
  select
    a.id, d.id, d.filename, d.jurisdiction, d.municipality,
    d.norm_type, d.norm_number, a.article_number, a.article_title,
    a.page_start, a.page_end, a.source_locator,
    coalesce(a.source_url, d.official_source_url), a.content,
    a.extraction_status, a.verification_status,
    case
      when regexp_replace(lower(btrim(a.article_number)),
        '[[:space:]]+', ' ', 'g') = q.article_key then 1.0
      else ts_rank_cd(a.search_vector, q.ts_query)
    end::real
  from public.document_articles a
  join public.documents d on d.id = a.document_id
  cross join query_parts q
  where length(btrim(coalesce(search_query, ''))) > 0
    and (
      regexp_replace(lower(btrim(a.article_number)),
        '[[:space:]]+', ' ', 'g') = q.article_key
      or a.search_vector @@ q.ts_query
    )
    and (filter_jurisdiction = 'Todas' or d.jurisdiction = filter_jurisdiction)
  order by
    case when regexp_replace(lower(btrim(a.article_number)),
      '[[:space:]]+', ' ', 'g') = q.article_key then 0 else 1 end,
    ts_rank_cd(a.search_vector, q.ts_query) desc,
    d.filename asc, a.article_number asc
  limit greatest(1, least(coalesce(max_results, 20), 50));
$$;

revoke all on function public.search_document_articles(text, text, integer) from public, anon, authenticated;
grant execute on function public.search_document_articles(text, text, integer) to service_role;

-- NormaArq · Migración 006: fuentes HTML y ubicadores normativos sin paginación ficticia.
alter table public.documents
  add column if not exists source_format text not null default 'pdf'
  check (source_format in ('pdf','html'));

alter table public.document_articles
  alter column page_start drop not null,
  alter column page_end drop not null,
  add column if not exists source_locator text,
  add column if not exists source_url text;

alter table public.document_articles
  drop constraint if exists document_articles_extraction_method_check;
alter table public.document_articles
  add constraint document_articles_extraction_method_check
  check (extraction_method in ('manual','pdf_text_heuristic','ocr','import','html_import'));

-- La búsqueda devuelve páginas para PDF y ubicadores/URL para HTML.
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
  select a.id, d.id, d.filename, d.jurisdiction, d.municipality,
    d.norm_type, d.norm_number, a.article_number, a.article_title,
    a.page_start, a.page_end, a.source_locator,
    coalesce(a.source_url, d.official_source_url), a.content,
    a.extraction_status, a.verification_status,
    ts_rank_cd(a.search_vector, websearch_to_tsquery('spanish', search_query))::real
  from public.document_articles a
  join public.documents d on d.id = a.document_id
  where length(btrim(coalesce(search_query, ''))) > 0
    and a.search_vector @@ websearch_to_tsquery('spanish', search_query)
    and (filter_jurisdiction = 'Todas' or d.jurisdiction = filter_jurisdiction)
  order by ts_rank_cd(a.search_vector, websearch_to_tsquery('spanish', search_query)) desc,
    d.filename asc, a.article_number asc
  limit greatest(1, least(coalesce(max_results, 20), 50));
$$;
revoke all on function public.search_document_articles(text, text, integer) from public, anon, authenticated;
grant execute on function public.search_document_articles(text, text, integer) to service_role;

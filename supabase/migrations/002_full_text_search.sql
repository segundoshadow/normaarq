-- NormaArq · Migración 002: búsqueda documental de texto completo en español.
-- Ejecutar una sola vez en Supabase > SQL Editor sobre el proyecto existente.

alter table public.document_pages
  add column if not exists search_vector tsvector
  generated always as (to_tsvector('spanish'::regconfig, coalesce(content, ''))) stored;

create index if not exists document_pages_search_vector_idx
  on public.document_pages using gin (search_vector);

create or replace function public.search_document_pages(
  search_query text,
  filter_jurisdiction text default 'Todas',
  max_results integer default 10
)
returns table (
  document_id uuid,
  filename text,
  jurisdiction text,
  municipality text,
  norm_type text,
  norm_number text,
  status text,
  official_source_name text,
  official_source_url text,
  page_number integer,
  content text,
  rank real
)
language sql
stable
security invoker
set search_path = public
as $$
  select
    d.id,
    d.filename,
    d.jurisdiction,
    d.municipality,
    d.norm_type,
    d.norm_number,
    d.status,
    d.official_source_name,
    d.official_source_url,
    p.page_number,
    p.content,
    ts_rank_cd(p.search_vector, websearch_to_tsquery('spanish', search_query))::real
  from public.document_pages p
  join public.documents d on d.id = p.document_id
  where length(btrim(coalesce(search_query, ''))) > 0
    and p.search_vector @@ websearch_to_tsquery('spanish', search_query)
    and (filter_jurisdiction = 'Todas' or d.jurisdiction = filter_jurisdiction)
  order by
    ts_rank_cd(p.search_vector, websearch_to_tsquery('spanish', search_query)) desc,
    d.filename asc,
    p.page_number asc
  limit greatest(1, least(coalesce(max_results, 10), 50));
$$;

revoke all on function public.search_document_pages(text, text, integer) from public, anon, authenticated;
grant execute on function public.search_document_pages(text, text, integer) to service_role;

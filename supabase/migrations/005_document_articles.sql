-- NormaArq · Migración 005: artículos y unidades normativas.
-- Los artículos se incorporan como unidades citables, pero nunca se consideran
-- verificados por el solo hecho de haber sido extraídos automáticamente.
create table if not exists public.document_articles (
  id bigint generated always as identity primary key,
  document_id uuid not null references public.documents(id) on delete cascade,
  article_number text not null,
  article_title text,
  content text not null,
  page_start integer not null check (page_start > 0),
  page_end integer not null check (page_end >= page_start),
  extraction_method text not null default 'manual'
    check (extraction_method in ('manual','pdf_text_heuristic','ocr','import')),
  extraction_status text not null default 'pendiente'
    check (extraction_status in ('pendiente','revisado','rechazado')),
  verification_status text not null default 'sin_verificar'
    check (verification_status in ('sin_verificar','verificado','requiere_revision')),
  evidence_note text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (document_id, article_number)
);
create index if not exists document_articles_document_idx
  on public.document_articles(document_id, page_start);
create index if not exists document_articles_number_idx
  on public.document_articles(article_number);
create index if not exists document_articles_content_search_idx
  on public.document_articles using gin (to_tsvector('spanish'::regconfig, coalesce(content,'')));
alter table public.document_articles enable row level security;
revoke all on public.document_articles from anon, authenticated;
grant select, insert, update, delete on public.document_articles to service_role;
grant usage, select on sequence public.document_articles_id_seq to service_role;

-- Índice y consulta de artículos con referencias a documento y paginación fuente.
alter table public.document_articles
  add column if not exists search_vector tsvector
  generated always as (
    to_tsvector('spanish'::regconfig,
      coalesce(article_number,'') || ' ' ||
      coalesce(article_title,'') || ' ' ||
      coalesce(content,''))
  ) stored;
create index if not exists document_articles_search_vector_idx
  on public.document_articles using gin (search_vector);

create or replace function public.search_document_articles(
  search_query text,
  filter_jurisdiction text default 'Todas',
  max_results integer default 20
)
returns table (
  article_id bigint, document_id uuid, filename text, jurisdiction text,
  municipality text, norm_type text, norm_number text, article_number text,
  article_title text, page_start integer, page_end integer, content text,
  extraction_status text, verification_status text, rank real
)
language sql stable security invoker set search_path = public
as $$
  select a.id, d.id, d.filename, d.jurisdiction, d.municipality,
    d.norm_type, d.norm_number, a.article_number, a.article_title,
    a.page_start, a.page_end, a.content, a.extraction_status,
    a.verification_status,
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

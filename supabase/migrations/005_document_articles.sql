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

begin;
create schema if not exists privado;
create table if not exists privado.administradores (
  usuario uuid primary key references auth.users(id) on delete cascade
);
revoke all on privado.administradores from public, anon, authenticated;
create or replace function privado.sctech_admin() returns boolean
language sql stable security definer set search_path = ''
as $$
  select exists(select 1 from privado.administradores where usuario = auth.uid())
$$;
revoke all on function privado.sctech_admin() from public, anon;
grant usage on schema privado to authenticated;
grant execute on function privado.sctech_admin() to authenticated;

create or replace function public.sctech_admin() returns boolean
language sql stable security invoker set search_path = ''
as $$
  select privado.sctech_admin()
$$;
revoke all on function public.sctech_admin() from public, anon;
grant execute on function public.sctech_admin() to authenticated;

create table if not exists public.sctech_publicaciones (
  id uuid primary key default gen_random_uuid(),
  creada timestamptz not null default now(),
  seccion text not null check (seccion in ('videos','podcasts','actividades','noticias')),
  titulo varchar(180) not null check (length(trim(titulo)) > 0),
  resumen varchar(500) not null default '',
  contenido text not null default '',
  enlace text not null default '' check (enlace='' or enlace like 'https://%'),
  publicada boolean not null default false
);
alter table public.sctech_publicaciones enable row level security;
revoke all on public.sctech_publicaciones from public, anon, authenticated;
grant select on public.sctech_publicaciones to anon, authenticated;
grant insert,update,delete on public.sctech_publicaciones to authenticated;
drop policy if exists lectura on public.sctech_publicaciones;
create policy lectura on public.sctech_publicaciones for select to anon, authenticated using (publicada);
drop policy if exists gestion on public.sctech_publicaciones;
create policy gestion on public.sctech_publicaciones for all to authenticated
using ((select public.sctech_admin())) with check ((select public.sctech_admin()));
commit;

select 'Configuración de SCtech completada' as resultado;

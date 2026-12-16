-- Ejecutar en SQL Editor después de panel.sql.
begin;

alter table public.sctech_publicaciones
  add column if not exists archivo_video text
  constraint sctech_archivo_video_valido check (
    archivo_video is null or (
      seccion in ('videos', 'podcasts')
      and archivo_video ~ '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\.(mp4|webm)$'
    )
  );

create unique index if not exists sctech_archivo_video_unico
on public.sctech_publicaciones (archivo_video)
where archivo_video is not null;

insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values ('sctech-videos', 'sctech-videos', false, 50000000, array['video/mp4', 'video/webm'])
on conflict (id) do update set
  public = false,
  file_size_limit = excluded.file_size_limit,
  allowed_mime_types = excluded.allowed_mime_types;

drop policy if exists sctech_video_publicado on storage.objects;
create policy sctech_video_publicado on storage.objects for select to anon, authenticated
using (
  bucket_id = 'sctech-videos' and exists (
    select 1 from public.sctech_publicaciones
    where publicada and archivo_video = storage.objects.name
  )
);

drop policy if exists sctech_video_admin_lectura on storage.objects;
create policy sctech_video_admin_lectura on storage.objects for select to authenticated
using (bucket_id = 'sctech-videos' and (select privado.sctech_admin()));

drop policy if exists sctech_video_admin_subida on storage.objects;
create policy sctech_video_admin_subida on storage.objects for insert to authenticated
with check (
  bucket_id = 'sctech-videos'
  and (select privado.sctech_admin())
  and name ~ '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\.(mp4|webm)$'
);

drop policy if exists sctech_video_admin_borrado on storage.objects;
create policy sctech_video_admin_borrado on storage.objects for delete to authenticated
using (
  bucket_id = 'sctech-videos'
  and (select privado.sctech_admin())
  and not exists (
    select 1 from public.sctech_publicaciones
    where archivo_video = storage.objects.name
  )
);

commit;

select 'Subida de videos de SCtech habilitada' as resultado;

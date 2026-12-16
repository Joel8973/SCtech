-- Ejecutar en SQL Editor después de panel.sql. Revierte todos los datos de prueba.
begin;
insert into public.sctech_publicaciones(seccion,titulo,publicada)
values ('videos','Prueba de permisos',false);
set local role anon;
do $$ begin
  if exists(select from public.sctech_publicaciones where not publicada)
     or has_table_privilege(current_user,'public.sctech_publicaciones','INSERT,UPDATE,DELETE')
  then raise exception 'Revisar permisos de visitante'; end if;
end $$;
reset role;
select set_config('request.jwt.claim.sub', gen_random_uuid()::text, true);
set local role authenticated;
do $$ begin
  if public.sctech_admin() or exists(select from public.sctech_publicaciones where not publicada)
  then raise exception 'Borradores expuestos'; end if;
  begin
    insert into public.sctech_publicaciones(seccion,titulo) values ('videos','Sin autorización');
    raise exception 'Escritura sin permiso';
  exception when insufficient_privilege then null;
  end;
end $$;
reset role;
select set_config('request.jwt.claim.sub',(select usuario::text from privado.administradores limit 1),true);
set local role authenticated;
do $$ begin
  if public.sctech_admin() is not true then raise exception 'Falta autorizar al administrador'; end if;
  insert into public.sctech_publicaciones(seccion,titulo) values ('videos','Prueba admin');
end $$;
rollback;

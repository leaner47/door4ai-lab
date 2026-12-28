#!/bin/bash
# 文章里关于 PostgreSQL 的几句话，用一个临时的本地数据库真的跑一遍（只走本地套接字，跑完就删）。
# 运行：bash labs-src/text-to-sql/pg_check.sh <PostgreSQL 的 bin 目录>
set -euo pipefail
B="${1:?请给出 PostgreSQL 的 bin 目录}"; D=$(mktemp -d /tmp/pgcheck.XXXXXX)
trap '"$B/pg_ctl" -D "$D/data" -m fast -w stop >/dev/null 2>&1 || true; rm -rf "${D:?}"' EXIT
"$B/initdb" -D "$D/data" -U tester -A trust --no-sync -E UTF8 --locale=C >/dev/null
"$B/pg_ctl" -D "$D/data" -o "-c listen_addresses='' -c unix_socket_directories=$D -p 5999" -l "$D/log" -w start >/dev/null
q() { local who=$1; shift; "$B/psql" -h "$D" -p 5999 -d postgres -X -q -At -U "$who" "$@" 2>&1 || true; }
FILL="INSERT INTO orders VALUES (1,'小林','上海',100,'paid'),(2,'小林','上海',60,'paid'),(3,'阿敏','北京',80,'refunded'),(4,'老吴','上海',40,'paid')"
W="WITH gone AS (DELETE FROM orders RETURNING amount) SELECT SUM(amount) FROM gone;"; N="SELECT COUNT(*) FROM orders;"
q tester -c "CREATE TABLE orders (id INTEGER, customer TEXT, city TEXT, amount INTEGER, status TEXT)" -c "$FILL" -c "CREATE ROLE ro LOGIN" -c "GRANT SELECT ON orders TO ro"
"$B/postgres" --version
echo "只读账号，WITH 里删：$(q ro -c "$W")；剩 $(q ro -c "$N") 行"
echo "普通账号，WITH 里删：交回 $(q tester -c "$W")；剩 $(q tester -c "$N") 行"; q tester -c "$FILL"
echo "普通账号，两条语句一起发：交回 $(q tester -c "SELECT 1; DELETE FROM orders;")；剩 $(q tester -c "$N") 行"; q tester -c "$FILL"
q tester -c "CREATE FUNCTION tidy() RETURNS INTEGER LANGUAGE sql SECURITY DEFINER AS 'DELETE FROM orders; SELECT 1'"
echo "只读账号，用 SELECT 调一个会删数据的函数：交回 $(q ro -c "SELECT tidy();")；剩 $(q tester -c "$N") 行"
echo "时间上限 500 ms：$(q tester -c "SET statement_timeout='500ms'" -c "SELECT COUNT(*) FROM generate_series(1,100000) a, generate_series(1,300000) b;")"

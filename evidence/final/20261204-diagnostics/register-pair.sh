(
  set -eu
  fail() { echo "$*" >&2; exit 1; }
  test "$(id -u)" = 0 || fail "Open the QNX guest root console first."
  test "$(uname -s)" = QNX && test "$(uname -r)" = 8.0.0 || fail "Expected the local QNX 8.0.0 guest."
  umask 077
  dir=/tmp/regain-final-t34-$$-$(date +%s)
  mkdir "$dir" || fail "The private staging path already exists or could not be created."
  cp /tmp/regain-20261128/regain-two-diag-297899947bf93b46 "$dir/paired"
  chmod 500 "$dir/paired"
  digest=$(openssl dgst -sha256 "$dir/paired")
  test "${digest##* }" = 297899947bf93b4651c10373823567c37856a3b9227c3b3d6a8014ecfe6fd400 || fail "Paired reader digest mismatch."
  if test -e /dev/regain/status; then
    set -- $(pidin -p 1208350 arguments | tail -n 1)
    test "${1-}" = 1208350 && test "${2-}" = /tmp/regain-root-sprint3/diag && test "${3-}" = two-diag-v2 ||
      fail "Unexpected diagnostic registration. Inspect the reader serving /dev/regain/status."
    kill 1208350
    sleep 1
  fi
  test ! -e /dev/regain/status || fail "The previous diagnostic reader still owns the status endpoint."
  exec "$dir/paired" final-t34-pair
)

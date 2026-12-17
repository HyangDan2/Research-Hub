#!/bin/bash
set -euo pipefail
TS=$(date +%Y%m%d-%H%M%S); B=/var/backups/hd2lab-close03-beta-$TS; echo "BACKUP=$B"
STG=/opt/hd2ai-beta-qa/runtime-staging; T=/tmp/close03beta
install -d -m 700 $B
# 1. consistent backups (code + config + data)
python3 $T/bk.py /var/lib/hd2lab-agcore $B/agcore-state
python3 $T/bk.py /var/www/services/AGTools/data $B/agtools-data
tar czf $B/etc-hd2lab-agcore.tgz -C /etc hd2lab-agcore
tar czf $B/dropins.tgz -C /etc/systemd/system hd2lab-agcore.service.d hd2lab-agtools.service.d
tar czf $B/fe-hd2ai-beta.tgz -C /var/www/HD2Lab hd2ai-beta
(cd $B && find . -type f ! -name SHA256SUMS -print0 | xargs -0 sha256sum > SHA256SUMS)
# 2. releases (git archive of the testbench refs; existing releases untouched)
for x in "agcore close03-wpa-ccf2e91 AGCore.git ccf2e9107831d2c9e0b76a3813421940df9041e8" "agtools close03-beta-50a0225 AGTools.git 50a0225da9ba2e114ea204ad8e379a30f9d17da9"; do
  set -- $x; R=/var/www/releases/$1/$2
  test ! -e $R; mkdir -p $R; git -C $STG/source-staging/repositories/$3 archive $4 | tar x -C $R; chown -R pi:pi $R; echo "release $R $(find $R -type f | wc -l) files"
done
# 3. Beta AGCore venv: copy of the current Beta venv + jsonschema (wheel downloaded once from PyPI, approved)
V=/opt/hd2lab-close03/agcore-venv; test ! -e $V; mkdir -p /opt/hd2lab-close03/wheels; cp -a /opt/hd2lab-r32/agcore-venv $V
$V/bin/python -m pip download -q --no-deps --only-binary :all: rpds-py==2026.9.1 -d /opt/hd2lab-close03/wheels
cp $STG/wheels/adapter/{referencing-0.37.0,attrs-26.1.0,jsonschema_specifications-2025.9.1}-*.whl /opt/hd2lab-close03/wheels/
$V/bin/python -m pip install -q --no-index --no-deps /opt/hd2lab-close03/wheels/*.whl
QS=$STG/venvs/agcore-close02/lib/python3.12/site-packages; SP=$($V/bin/python -c "import sysconfig;print(sysconfig.get_paths()['purelib'])")
cp -a $QS/jsonschema $QS/jsonschema-4.23.0.dist-info $SP/
sed -i "1s|^#!.*python.*$|#!$V/bin/python|" $V/bin/uvicorn $V/bin/pip* 2>/dev/null || true
$V/bin/python -c "import jsonschema, rpds; from jsonschema import Draft202012Validator; print('venv ok', jsonschema.__version__)"
ls -l /opt/hd2lab-close03/wheels; sha256sum /opt/hd2lab-close03/wheels/rpds_py*
# 4. Beta-only AGTools data from the consistent backup copy; Public tenant removed with AGTools' own verified delete
D=/var/lib/hd2lab-agtools-beta/data; test ! -e $D; mkdir -p $D
python3 $T/bk.py $B/agtools-data $D "generated_docx,knowledge"
chown -R pi:pi /var/lib/hd2lab-agtools-beta

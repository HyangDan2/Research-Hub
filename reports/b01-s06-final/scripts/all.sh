# All scripted-model checks on one running candidate. Usage: all.sh <log dir>
S=/private/tmp/claude-501/s/035365726350/scratchpad; F=$S/fin; L=$1; mkdir -p $L; Y=$S/venv-stack/bin/python
one(){ n=$1; shift; "$@" > $L/$n.log 2>&1; echo "$n rc=$? PASS=$(grep -cE '(^|[^A-Z_])PASS' $L/$n.log) FAIL=$(grep -cE '(^|[^A-Z_])FAIL' $L/$n.log)"; }
cd $F; $Y fixtures.py $F/state/folders/docs; for n in c07 tools_sweep formats gate_c gate_d gate_d2 gate_d3 excl extedit refuse loops gate_rest tgt; do one $n $Y $n.py; done
cd $S; one nosource $Y $F/nosource.py; for n in gate_a gate_b gate_rc2; do ST_DIR=$F/state one $n $Y $n.py; done

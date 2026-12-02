#!/usr/bin/env bash
# labctl - your lab assistant.
#
#   labctl doctor        check that this codespace can run the labs
#   labctl hello N       sign the attendance book for lab N (do this first!)
#   labctl start-lab N   set up lab N from scratch (1-10)
#   labctl resume        bring the current lab back after a restart
#   labctl save          save network device configs into my-work/saved/
#   labctl check N       mark your lab N work and write the evidence file
#   labctl submit N      check N, then upload my-work/ to your GitHub repo
#   labctl exam N        answer the theory exam of mock lab N (5 or 10) and submit it
#   labctl status        which lab is running
#   labctl stop          clear the lab away
#   labctl update        pull the newest lab sheets from your lecturer
set -u
HERE="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
HOME_DIR="${CCNA_HOME:-$(dirname "$HERE")}"
cd "$HOME_DIR" || exit 1
# shellcheck disable=SC1091
. "$HERE/kit.conf"
CUR="$HOME/.aplus/current-lab"
WORK="$HOME_DIR/my-work"
USER_NAME="${GITHUB_USER:-$(whoami)}"
mkdir -p "$HOME/.aplus" "$WORK/evidence" "$WORK/answers" "$WORK/saved" "$WORK/captures" "$WORK/exam" "$WORK/bench"
touch "$WORK/attendance.log"

ok()   { printf '  \e[32m✔\e[0m %s\n' "$*"; }
bad()  { printf '  \e[31m✘\e[0m %s\n' "$*"; }
info() { printf '\e[1m%s\e[0m\n' "$*"; }
die()  { printf '\e[31mlabctl: %s\e[0m\n' "$*" >&2; exit 1; }

lab_num() {
  [[ "${1:-}" =~ ^[0-9]+$ ]] || die "give a lab number, e.g. labctl $2 3"
  local n=$((10#$1))
  [ -f "$HOME_DIR/scenarios/lab$(printf %02d "$n").json" ] || die "there is no lab $n yet (labs 1-10)."
  echo "$n"
}

current() { cat "$CUR" 2>/dev/null; }

lab_sheet() { ls "$HOME_DIR"/labs/lab"$(printf %02d "$1")"-*.md 2>/dev/null | head -1; }

push_work() {
  local msg="$1"
  git add my-work >/dev/null 2>&1
  git commit -qm "$msg" >/dev/null 2>&1 || true
  if ! git remote get-url origin >/dev/null 2>&1; then
    bad "This codespace is not linked to a repository, so nothing was uploaded."
    echo "    Fix: Source Control panel -> Publish Branch -> Publish to GitHub private repository,"
    echo "    or create your own repo from the template (see labs/00-getting-started.md)."
    return 1
  fi
  git pull -q --rebase --autostash >/dev/null 2>&1 || true
  if git push -q 2>/tmp/labctl-push.err || git push -q -u origin HEAD 2>>/tmp/labctl-push.err; then
    ok "Uploaded to $(git remote get-url origin | sed 's#.*github.com[:/]##; s#\.git$##')"
  else
    bad "Upload failed:"; sed 's/^/    /' /tmp/labctl-push.err | tail -5
    if grep -q "git-lfs" /tmp/labctl-push.err; then
      echo "    Fix: rm -f .git/hooks/pre-push .git/hooks/post-checkout .git/hooks/post-commit .git/hooks/post-merge"
    fi
    return 1
  fi
}

attend() {   # attend EVENT LAB
  printf '%s\t%s\tlab=%s\tuser=%s\tcodespace=%s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$1" "$2" \
    "$USER_NAME" "${CODESPACE_NAME:-local}" >> "$WORK/attendance.log"
}

cmd="${1:-help}"; shift || true
case "$cmd" in
  help|-h|--help)
    sed -n '2,16p' "$0" | sed 's/^# \{0,1\}//' ;;

  doctor)
    info "A+ Lab Kit health check for $USER_NAME"
    fails=0
    if [ -n "${CODESPACES:-}" ]; then ok "Running in GitHub Codespaces"; else bad "Not in Codespaces (fine for testing)"; fi
    origin="$(git remote get-url origin 2>/dev/null || true)"
    if [ -z "$origin" ]; then bad "No linked repository: labctl submit will not work"; fails=$((fails+1))
    elif echo "$origin" | grep -qi "$TEMPLATE_REPO"; then bad "You are inside the TEMPLATE, not your own copy. Create your own repo (getting-started 1.2)"; fails=$((fails+1))
    else ok "Linked to your repo: $(echo "$origin" | sed 's#.*github.com[:/]##; s#\.git$##')"; fi
    repo_name="$(basename -s .git "$origin" 2>/dev/null)"
    if [ -n "$origin" ] && ! echo "$repo_name" | grep -qi "$REPO_HINT"; then
      bad "Repo name '$repo_name' must contain '$REPO_HINT' or your lecturer cannot see it"; fails=$((fails+1)); fi
    if sudo -n true 2>/dev/null; then ok "sudo works"; else bad "sudo is not available"; fails=$((fails+1)); fi
    for b in vtysh /usr/lib/frr/zebra /usr/lib/frr/ospfd /usr/lib/frr/staticd tcpdump dnsmasq iptables python3; do
      if command -v "$b" >/dev/null 2>&1 || [ -x "$b" ]; then ok "$(basename "$b") installed"; else bad "$(basename "$b") missing"; fails=$((fails+1)); fi
    done
    if command -v udhcpc >/dev/null || busybox udhcpc --help >/dev/null 2>&1; then ok "DHCP client installed"
    else bad "DHCP client missing (only lab 9 needs it)"; fi
    if command -v vtysh >/dev/null; then ok "FRRouting $(vtysh --version 2>/dev/null | head -1 | awk '{print $NF}')"; fi
    for b in parted mkfs.ext4 mkfs.exfat mkfs.ntfs losetup cron tar; do
      if command -v "$b" >/dev/null 2>&1; then ok "$b installed"; else bad "$b missing"; fails=$((fails+1)); fi
    done
    if python3 "$HERE/bench.py" help >/dev/null 2>&1; then ok "Repair bench simulator runs"; else bad "bench.py does not run"; fails=$((fails+1)); fi
    # Real test: a virtual disk.
    sudo mkdir -p /var/lib/aplus && sudo truncate -s 16M /var/lib/aplus/doctor.img
    sudo python3 -c "import sys; sys.path.insert(0,'$HERE'); import disklab; disklab.ensure_loop_nodes()" 2>/dev/null
    if dev=$(sudo losetup --find --show /var/lib/aplus/doctor.img 2>/dev/null) && sudo mkfs.ext4 -q "$dev" >/dev/null 2>&1; then
      ok "Virtual disks work (made and formatted a test disk)"; sudo losetup -d "$dev"
    else bad "Cannot make virtual disks (only lab 4 needs them)"; fails=$((fails+1)); fi
    sudo rm -f /var/lib/aplus/doctor.img
    # Real test: two rooms, one cable, one ping.
    sudo ip netns del doc1 2>/dev/null; sudo ip netns del doc2 2>/dev/null
    if sudo ip netns add doc1 2>/dev/null && sudo ip netns add doc2 \
       && sudo ip link add dva type veth peer name dvb \
       && sudo ip link set dva netns doc1 && sudo ip link set dvb netns doc2 \
       && sudo ip -n doc1 addr add 10.99.0.1/30 dev dva && sudo ip -n doc2 addr add 10.99.0.2/30 dev dvb \
       && sudo ip -n doc1 link set dva up && sudo ip -n doc2 link set dvb up \
       && sudo ip netns exec doc1 ping -c 1 -W 2 10.99.0.2 >/dev/null; then
      ok "Virtual cables work (test ping between two virtual devices succeeded)"
    else bad "Cannot build virtual networks. The codespace may be using the wrong image: rebuild it"; fails=$((fails+1)); fi
    sudo ip netns del doc1 2>/dev/null; sudo ip netns del doc2 2>/dev/null
    echo
    if [ "$fails" -eq 0 ]; then info "All good. Take a screenshot of this for your lecturer, then: labctl hello 1"
    else info "$fails problem(s) found. See labs/00-getting-started.md section 5 (Troubleshooting)."; fi
    ;;

  hello)
    n="$(lab_num "${1:-}" hello)" || exit 1
    attend hello "$n"
    info "Signed in for lab $n as $USER_NAME at $(date -u +%H:%M) UTC."
    push_work "Attendance: lab $n" ;;

  start-lab)
    n="$(lab_num "${1:-}" start-lab)" || exit 1
    nn=$(printf %02d "$n")
    info "Setting up lab $n..."
    ans="$WORK/answers/lab$nn.md"; tmpl="$HOME_DIR/labs/answers/lab$nn.md"
    [ -f "$ans" ] || { [ -f "$tmpl" ] && cp "$tmpl" "$ans"; }
    files="$HOME_DIR/labs/files/lab$nn"
    if [ -d "$files" ]; then            # starter files (never overwrites yours)
      mkdir -p "$WORK/lab$nn"; cp -rn "$files"/. "$WORK/lab$nn/" 2>/dev/null
    fi
    sudo -E python3 "$HERE/labsetup.py" up "$n" || die "could not set up lab $n (try: labctl doctor)"
    echo "$n" > "$CUR"
    sudo chown -R "$(id -u):$(id -g)" "$WORK" 2>/dev/null
    echo
    echo "Lab sheet:     $(lab_sheet "$n" | sed "s#$HOME_DIR/##")"
    [ -f "$ans" ] && echo "Your answers:  my-work/answers/$(basename "$ans")"
    [ -d "$WORK/lab$nn" ] && echo "Lab files:     my-work/lab$nn/"
    [ -f "$HOME_DIR/topologies/lab$nn.json" ] && echo "Network map:   net topo"
    [ -f "$WORK/bench/lab$nn.json" ] && echo "Repair bench:  bench"
    ;;

  resume)
    n="$(current)"; [ -n "$n" ] || die "no lab in progress. Use: labctl start-lab N"
    info "Rebuilding lab $n and restoring my-work/saved/lab$(printf %02d "$n")..."
    sudo -E python3 "$HERE/labsetup.py" resume "$n" ;;

  save)
    n="$(current)"; [ -n "$n" ] && sudo -E python3 "$HERE/labsetup.py" save "$n"; echo "Saved." ;;

  check|submit)
    n="$(lab_num "${1:-}" "$cmd")" || exit 1
    cur="$(current)"
    if [ "$cur" != "$n" ] || [ ! -f /var/lib/aplus/lab.json ]; then
      die "lab $n is not the running lab (running: ${cur:-none}). Run: labctl start-lab $n  (or labctl resume)"
    fi
    sudo -E python3 "$HERE/labsetup.py" save "$n" >/dev/null
    sudo -E USER_NAME="$USER_NAME" python3 "$HERE/checks.py" "$n"
    rc=$?
    sudo chown -R "$(id -u):$(id -g)" "$WORK" 2>/dev/null
    if [ "$cmd" = "submit" ]; then
      attend submit "$n"
      push_work "Submit lab $n" && info "Lab $n submitted. You can keep working and submit again; the last upload counts."
      if [ -f "$HOME_DIR/labs/exams/lab$(printf %02d "$n").json" ] && \
         ! grep -qs '"submitted_at": "' "$WORK"/exam/*lab$(printf %02d "$n")_*.json; then
        printf '\e[33mReminder: your theory exam is not handed in yet. Run: labctl exam %s\e[0m\n' "$n"
      fi
    else
      echo "Not uploaded yet. When you are happy: labctl submit $n"
    fi
    exit $rc ;;

  exam)
    n="$(lab_num "${1:-}" exam)" || exit 1
    nn=$(printf %02d "$n")
    paper="$HOME_DIR/labs/exams/lab$nn.json"
    [ -f "$paper" ] || die "lab $n has no theory exam. The mock exams are labs 5 and 10."
    [ "${2:-}" = "--receipt" ] && { python3 "$HERE/exam.py" "$paper" "$WORK/exam" "$USER_NAME" --receipt; exit 0; }
    attend exam-open "$n"
    python3 "$HERE/exam.py" "$paper" "$WORK/exam" "$USER_NAME"
    rc=$?
    if [ $rc -eq 10 ]; then
      attend exam-submit "$n"
      push_work "Submit theory exam lab $n" && info "Theory exam for lab $n handed in. Your receipt: my-work/exam/"
    elif [ $rc -eq 0 ]; then
      push_work "Exam progress lab $n" >/dev/null 2>&1 && echo "(Progress backed up to your repo.)"
    fi
    exit 0 ;;

  status)
    echo "Current lab: $(current || echo none)"
    [ -f /run/netlab/state.json ] && sudo python3 "$HERE/netlab.py" status
    [ -f "$WORK/bench/lab$(printf %02d "$(current)").json" ] 2>/dev/null && echo "Repair bench: run  bench"
    true ;;

  stop)
    sudo -E python3 "$HERE/labsetup.py" down && rm -f "$CUR" ;;

  update)
    info "Fetching the newest lab sheets from $TEMPLATE_REPO..."
    git fetch -q "https://github.com/$TEMPLATE_REPO.git" main || die "could not reach $TEMPLATE_REPO"
    git checkout FETCH_HEAD -- labs scripts topologies scenarios docs .devcontainer README.md 2>/dev/null \
      || die "update failed"
    chmod +x scripts/*.sh scripts/*.py scripts/*.script 2>/dev/null
    git add labs scripts topologies scenarios docs .devcontainer README.md
    git commit -qm "Update lab kit from $TEMPLATE_REPO" && ok "Updated. Your my-work/ folder was not touched." \
      || ok "Already up to date."
    push_work "Update lab kit" >/dev/null 2>&1 || true ;;

  *)
    die "unknown command '$cmd'. Run: labctl help" ;;
esac

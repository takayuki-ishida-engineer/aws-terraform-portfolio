// Command gotufv05 (correction 01) runs the Go TUF positive cases and V05-07..12
// against the real go-tuf/v2 Updater/TrustedMetadata with an offline in-memory
// Fetcher. Only transport is replaced; no TUF decision is mocked.
//
// Final closure (OD-Q2R-VERIFY-FINAL-CLOSURE-01): any non-PASS (incl. NOT_TESTED) exits non-zero;
// forbidden request entries ending in "/" are prefixes; target directory scan errors fail closed;
// result case IDs must equal the expected matrix IDs exactly; V05-08 allows the snapshot download but
// forbids trusting/saving it (cached snapshot bytes unchanged) and any targets metadata/target request.
//
// Corrections (OD-Q2R-VERIFY-CORRECTION-01):
//   - POS-02 reuses the POS-01 cache (no RemoveAll) and proves reuse by the
//     request log and FindCachedTarget.
//   - A negative passes only when outcome, error type and reason substring all
//     equal the pre-fixed expectation.
//   - Every case checks the targets directory: negatives must leave no file.
//   - V05-09 is timestamp replay (older signed timestamp against a cached newer one).
//   - V05-10 is timestamp expiration (fresh fetch, reference time after expiry).
//   - Snapshot replay and root expiration are kept as auxiliary evidence.
package main

import (
	"bytes"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"io/fs"
	"os"
	"path/filepath"
	"reflect"
	"sort"
	"strings"
	"time"

	"github.com/theupdateframework/go-tuf/v2/metadata"
	"github.com/theupdateframework/go-tuf/v2/metadata/config"
	"github.com/theupdateframework/go-tuf/v2/metadata/updater"
)

const (
	metaURL    = "https://tuf-repo-cdn.sigstore.dev"
	targetsURL = "https://tuf-repo-cdn.sigstore.dev/targets"
	target     = "trusted_root.json"
	targetSHA  = "6494e21ea73fa7ee769f85f57d5a3e6a08725eae1e38c755fc3517c9e6bc0b66"
	replaySHA  = "d195f2b0e441b91432816fadb78c80f6d12e6b3bab2f445ec1c2c43676e3b3fc" // retained signed timestamp v845
)

// Expectation is fixed before execution and exported as expected-matrix.json.
type Expectation struct {
	ID             string   `json:"id"`
	Case           string   `json:"case"`
	Outcome        string   `json:"outcome"`
	ErrType        string   `json:"error_type,omitempty"`
	Reason         string   `json:"reason_substring,omitempty"`
	MustRequest    []string `json:"must_request,omitempty"`
	MustNotRequest []string `json:"must_not_request,omitempty"`
	TargetWritten  bool     `json:"target_written"`
	Auxiliary      bool     `json:"auxiliary,omitempty"`
}

var matrix = []Expectation{
	{ID: "POS-01", Case: "full update from root v15; verified target written", Outcome: "ACCEPT", TargetWritten: true,
		MustRequest: []string{"/16.root.json", "/timestamp.json", "/166.snapshot.json", "/14.targets.json", "/targets/" + targetSHA + "." + target}},
	{ID: "POS-02", Case: "valid cache reuse of POS-01 (equal-version timestamp discarded, cached snapshot/targets/target reused)", Outcome: "ACCEPT", TargetWritten: true,
		MustRequest: []string{"/timestamp.json"}, MustNotRequest: []string{"/166.snapshot.json", "/14.targets.json", "/targets/" + targetSHA + "." + target}},
	{ID: "V05-07", Case: "root rollback: v15 served in the v17 slot", Outcome: "REJECT", ErrType: "*metadata.ErrBadVersionNumber", Reason: "expected 17, got 15"},
	{ID: "V05-08", Case: "freeze: cached timestamp v850 stale (ref time after expiry), remote replays the same version", Outcome: "REJECT", ErrType: "*metadata.ErrExpiredMetadata", Reason: "timestamp.json is expired",
		MustNotRequest: []string{"/14.targets.json", "/targets/"}},
	{ID: "V05-09", Case: "timestamp replay: older signed timestamp v845 against cached v850", Outcome: "REJECT", ErrType: "*metadata.ErrBadVersionNumber", Reason: "new timestamp version 845 must be >= 850",
		MustNotRequest: []string{"/166.snapshot.json"}},
	{ID: "V05-10", Case: "timestamp expiration: fresh fetch, ref time = timestamp.expires + 1s", Outcome: "REJECT", ErrType: "*metadata.ErrExpiredMetadata", Reason: "timestamp.json is expired",
		MustNotRequest: []string{"/166.snapshot.json"}},
	{ID: "V05-11", Case: "root threshold: v16 with 2 of 3 required signatures", Outcome: "REJECT", ErrType: "*metadata.ErrUnsignedMetadata", Reason: "not enough signatures, got 2, want 3"},
	{ID: "V05-12", Case: "wrong target digest, same length", Outcome: "REJECT", ErrType: "*metadata.ErrLengthOrHashMismatch", Reason: "hash verification failed"},
	{ID: "AUX-SNAPSHOT-REPLAY", Case: "snapshot v165 served where timestamp requires v166", Outcome: "REJECT", ErrType: "*metadata.ErrBadVersionNumber", Reason: "expected 166, got 165", Auxiliary: true},
	{ID: "AUX-ROOT-EXPIRED", Case: "ref time after final root expiry", Outcome: "REJECT", ErrType: "*metadata.ErrExpiredMetadata", Reason: "final root.json is expired", Auxiliary: true},
}

type offline struct {
	files    map[string][]byte
	requests []string
}

func (o *offline) DownloadFile(u string, maxLength int64, _ time.Duration) ([]byte, error) {
	o.requests = append(o.requests, strings.TrimPrefix(strings.TrimPrefix(u, targetsURL), metaURL))
	if strings.HasPrefix(u, targetsURL) {
		o.requests[len(o.requests)-1] = "/targets" + strings.TrimPrefix(u, targetsURL)
	}
	b, ok := o.files[u]
	if !ok {
		return nil, &metadata.ErrDownloadHTTP{StatusCode: 404, URL: u}
	}
	if int64(len(b)) > maxLength {
		return nil, &metadata.ErrDownloadLengthMismatch{Msg: "exceeds max length"}
	}
	return append([]byte(nil), b...), nil
}

type Result struct {
	Expectation
	Measured struct {
		Outcome        string   `json:"outcome"`
		ErrType        string   `json:"error_type,omitempty"`
		Error          string   `json:"error,omitempty"`
		Requests       []string `json:"requests"`
		TargetFiles    []string `json:"target_dir_files"`
		TargetWritten  bool     `json:"target_written_exact_digest"`
		CacheReuse     bool     `json:"cached_target_found_before_download,omitempty"`
		ScanError      string   `json:"target_scan_error,omitempty"`
		SnapshotBefore string   `json:"cached_snapshot_sha256_before"`
		SnapshotAfter  string   `json:"cached_snapshot_sha256_after"`
	} `json:"measured"`
	Pass   bool   `json:"pass"`
	Status string `json:"status"`
}

func must[T any](v T, err error) T {
	if err != nil {
		panic(err)
	}
	return v
}

func check(err error) {
	if err != nil {
		panic(err)
	}
}

func targetFiles(dir string) ([]string, error) {
	var out []string
	err := filepath.WalkDir(dir, func(p string, d fs.DirEntry, err error) error {
		if err != nil {
			return err
		}
		if !d.IsDir() {
			rel, e := filepath.Rel(dir, p)
			if e != nil {
				return e
			}
			out = append(out, rel)
		}
		return nil
	})
	sort.Strings(out)
	return out, err
}

func fileSHA(p string) string {
	b, err := os.ReadFile(p)
	if err != nil {
		return "ABSENT"
	}
	s := sha256.Sum256(b)
	return hex.EncodeToString(s[:])
}

func copyDir(src, dst string) {
	check(os.RemoveAll(dst))
	check(filepath.WalkDir(src, func(p string, d fs.DirEntry, err error) error {
		check(err)
		rel, _ := filepath.Rel(src, p)
		t := filepath.Join(dst, rel)
		if d.IsDir() {
			return os.MkdirAll(t, 0o700)
		}
		return os.WriteFile(t, must(os.ReadFile(p)), 0o600)
	}))
}

// run executes one case. cache is kept as given (never removed here).
func run(e Expectation, cache string, initialRoot []byte, files map[string][]byte, ref time.Time) Result {
	r := Result{Expectation: e}
	check(os.MkdirAll(filepath.Join(cache, "targets"), 0o700))
	r.Measured.SnapshotBefore = fileSHA(filepath.Join(cache, "snapshot.json"))
	f := &offline{files: files}
	cfg := must(config.New(metaURL, initialRoot))
	cfg.LocalMetadataDir = cache
	cfg.LocalTargetsDir = filepath.Join(cache, "targets")
	cfg.RemoteTargetsURL = targetsURL
	cfg.PrefixTargetsWithHash = true
	cfg.Fetcher = f
	up, err := updater.New(cfg)
	var out string
	if err == nil {
		up.UnsafeSetRefTime(ref)
		err = up.Refresh()
	}
	if err == nil {
		var ti *metadata.TargetFiles
		ti, err = up.GetTargetInfo(target)
		if err == nil {
			if p, _, e2 := up.FindCachedTarget(ti, ""); e2 == nil && p != "" {
				out, r.Measured.CacheReuse = p, true
			} else {
				out, _, err = up.DownloadTarget(ti, "", "")
			}
		}
	}
	if out != "" {
		if b, e2 := os.ReadFile(out); e2 == nil {
			s := sha256.Sum256(b)
			r.Measured.TargetWritten = hex.EncodeToString(s[:]) == targetSHA
		}
	}
	r.Measured.Requests = f.requests
	tf, scanErr := targetFiles(filepath.Join(cache, "targets"))
	r.Measured.TargetFiles = tf
	if scanErr != nil {
		r.Measured.ScanError = scanErr.Error()
	}
	r.Measured.SnapshotAfter = fileSHA(filepath.Join(cache, "snapshot.json"))
	if err != nil {
		r.Measured.Outcome, r.Measured.ErrType, r.Measured.Error = "REJECT", fmt.Sprintf("%T", err), err.Error()
	} else {
		r.Measured.Outcome = "ACCEPT"
	}
	has := func(p string) bool {
		for _, q := range r.Measured.Requests {
			if q == p || (strings.HasSuffix(p, "/") && strings.HasPrefix(q, p)) {
				return true
			}
		}
		return false
	}
	ok := scanErr == nil && r.Measured.Outcome == e.Outcome && r.Measured.TargetWritten == e.TargetWritten
	if e.Outcome == "REJECT" && r.Measured.SnapshotBefore != "ABSENT" {
		ok = ok && r.Measured.SnapshotBefore == r.Measured.SnapshotAfter // no untrusted snapshot saved over the cache
	}
	if e.Outcome == "REJECT" {
		ok = ok && r.Measured.ErrType == e.ErrType && strings.Contains(r.Measured.Error, e.Reason) &&
			len(r.Measured.TargetFiles) == 0
	}
	for _, p := range e.MustRequest {
		ok = ok && has(p)
	}
	for _, p := range e.MustNotRequest {
		ok = ok && !has(p)
	}
	if e.ID == "POS-02" {
		ok = ok && r.Measured.CacheReuse
	}
	r.Pass, r.Status = ok, map[bool]string{true: "PASS", false: "FAIL"}[ok]
	return r
}

func main() {
	fx, work, out := os.Args[1], os.Args[2], os.Args[3]
	ref := must(time.Parse(time.RFC3339, os.Args[4]))
	rd := func(n string) []byte { return must(os.ReadFile(filepath.Join(fx, n))) }
	root15, root16, snap165, tsBytes := rd("15.root.json"), rd("16.root.json"), rd("165.snapshot.json"), rd("timestamp.json")
	var ts struct {
		Signed struct {
			Expires time.Time `json:"expires"`
			Version int64     `json:"version"`
		} `json:"signed"`
	}
	check(json.Unmarshal(tsBytes, &ts))
	base := map[string][]byte{
		metaURL + "/16.root.json":                   root16,
		metaURL + "/timestamp.json":                 tsBytes,
		metaURL + "/166.snapshot.json":              rd("166.snapshot.json"),
		metaURL + "/14.targets.json":                rd("14.targets.json"),
		targetsURL + "/" + targetSHA + "." + target: rd(targetSHA + ".trusted_root.json"),
	}
	clone := func(edit func(map[string][]byte)) map[string][]byte {
		m := map[string][]byte{}
		for k, v := range base {
			m[k] = v
		}
		if edit != nil {
			edit(m)
		}
		return m
	}
	check(os.WriteFile(filepath.Join(out, "expected-matrix-v2.json"), must(json.MarshalIndent(matrix, "", " ")), 0o600))
	exp := map[string]Expectation{}
	for _, e := range matrix {
		exp[e.ID] = e
	}
	fresh := func(id string) string {
		d := filepath.Join(work, id)
		check(os.RemoveAll(d))
		return d
	}
	var res []Result
	posCache := fresh("POS")
	res = append(res, run(exp["POS-01"], posCache, root15, clone(nil), ref))
	posSnapshot := filepath.Join(work, "POS-after-01")
	copyDir(posCache, posSnapshot) // trusted cache state after POS-01, used as base for cached cases
	cachedRoot := func(d string) []byte { return must(os.ReadFile(filepath.Join(d, "root.json"))) }
	res = append(res, run(exp["POS-02"], posCache, cachedRoot(posCache), clone(nil), ref))
	res = append(res, run(exp["V05-07"], fresh("V05-07"), root16, clone(func(m map[string][]byte) { m[metaURL+"/17.root.json"] = root15 }), ref))
	c08 := fresh("V05-08")
	copyDir(posSnapshot, c08)
	check(os.RemoveAll(filepath.Join(c08, "targets")))
	res = append(res, run(exp["V05-08"], c08, cachedRoot(c08), clone(nil), ts.Signed.Expires.Add(time.Second)))
	if b, err := os.ReadFile(filepath.Join(fx, "timestamp.v845.json")); err == nil && func() bool { s := sha256.Sum256(b); return hex.EncodeToString(s[:]) == replaySHA }() {
		c09 := fresh("V05-09")
		copyDir(posSnapshot, c09)
		check(os.RemoveAll(filepath.Join(c09, "targets")))
		res = append(res, run(exp["V05-09"], c09, cachedRoot(c09), clone(func(m map[string][]byte) { m[metaURL+"/timestamp.json"] = b }), ref))
	} else {
		r := Result{Expectation: exp["V05-09"], Status: "NOT_TESTED_FIXTURE_ABSENT"}
		r.Measured.Outcome = "NOT_RUN"
		res = append(res, r)
	}
	res = append(res, run(exp["V05-10"], fresh("V05-10"), root15, clone(nil), ts.Signed.Expires.Add(time.Second)))
	var env map[string]json.RawMessage
	check(json.Unmarshal(root16, &env))
	var sigs []json.RawMessage
	check(json.Unmarshal(env["signatures"], &sigs))
	env["signatures"] = must(json.Marshal(sigs[:2]))
	thr := must(json.Marshal(env))
	res = append(res, run(exp["V05-11"], fresh("V05-11"), root15, clone(func(m map[string][]byte) { m[metaURL+"/16.root.json"] = thr }), ref))
	res = append(res, run(exp["V05-12"], fresh("V05-12"), root15, clone(func(m map[string][]byte) {
		k := targetsURL + "/" + targetSHA + "." + target
		bad := append([]byte(nil), m[k]...)
		bad[bytes.IndexByte(bad, 'a')] = 'b'
		m[k] = bad
	}), ref))
	res = append(res, run(exp["AUX-SNAPSHOT-REPLAY"], fresh("AUX-1"), root15, clone(func(m map[string][]byte) { m[metaURL+"/166.snapshot.json"] = snap165 }), ref))
	res = append(res, run(exp["AUX-ROOT-EXPIRED"], fresh("AUX-2"), root15, clone(nil), time.Date(2027, 4, 22, 19, 27, 32, 0, time.UTC)))
	summary := map[string]int{}
	var got, want []string
	for _, r := range res {
		summary[r.Status]++
		got = append(got, r.ID)
	}
	for _, e := range matrix {
		want = append(want, e.ID)
	}
	sort.Strings(got)
	sort.Strings(want)
	sameMatrix := reflect.DeepEqual(got, want)
	doc := map[string]any{"engine": "go-tuf/v2 v2.4.2 Updater (real); offline Fetcher", "ref_time": ref, "timestamp_fixture_version": ts.Signed.Version,
		"results": res, "summary": summary, "all_cases_present": sameMatrix}
	b := must(json.MarshalIndent(doc, "", " "))
	os.Stdout.Write(append(b, '\n'))
	if !sameMatrix || summary["PASS"] != len(matrix) {
		os.Exit(1) // any FAIL, NOT_TESTED or missing/extra case is non-zero
	}
}

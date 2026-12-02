// Command gotufv05 runs the Go TUF positive case and V05-07..12 against the real
// go-tuf/v2 Updater/TrustedMetadata with an offline in-memory Fetcher.
// No network, no TUF decision is mocked; only transport is replaced.
package main

import (
	"bytes"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"path/filepath"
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
)

type offline struct{ files map[string][]byte }

// DownloadFile serves fixture bytes only; unknown URLs return the library's 404 error type.
func (o *offline) DownloadFile(u string, maxLength int64, _ time.Duration) ([]byte, error) {
	b, ok := o.files[u]
	if !ok {
		return nil, &metadata.ErrDownloadHTTP{StatusCode: 404, URL: u}
	}
	if int64(len(b)) > maxLength {
		return nil, &metadata.ErrDownloadLengthMismatch{Msg: "exceeds max length"}
	}
	return append([]byte(nil), b...), nil
}

type result struct {
	ID       string `json:"id"`
	Case     string `json:"case"`
	Expected string `json:"expected"`
	Outcome  string `json:"outcome"`
	ErrType  string `json:"error_type,omitempty"`
	Error    string `json:"error,omitempty"`
	Written  bool   `json:"target_written"`
	Pass     bool   `json:"pass"`
}

func must(b []byte, err error) []byte {
	if err != nil {
		panic(err)
	}
	return b
}

func fixtures(dir string) map[string][]byte {
	rd := func(n string) []byte { return must(os.ReadFile(filepath.Join(dir, n))) }
	return map[string][]byte{
		metaURL + "/16.root.json":      rd("16.root.json"),
		metaURL + "/timestamp.json":    rd("timestamp.json"),
		metaURL + "/166.snapshot.json": rd("166.snapshot.json"),
		metaURL + "/14.targets.json":   rd("14.targets.json"),
		targetsURL + "/" + targetSHA + "." + target: rd(targetSHA + ".trusted_root.json"),
	}
}

func run(dir, work, id, name, expected string, initialRoot []byte, files map[string][]byte, ref time.Time) result {
	r := result{ID: id, Case: name, Expected: expected}
	cache := filepath.Join(work, id)
	_ = os.RemoveAll(cache)
	must(nil, os.MkdirAll(filepath.Join(cache, "targets"), 0o700))
	cfg, err := config.New(metaURL, initialRoot)
	if err != nil {
		panic(err)
	}
	cfg.LocalMetadataDir = cache
	cfg.LocalTargetsDir = filepath.Join(cache, "targets")
	cfg.RemoteTargetsURL = targetsURL
	cfg.PrefixTargetsWithHash = true
	cfg.Fetcher = &offline{files: files}
	up, err := updater.New(cfg)
	if err == nil {
		up.UnsafeSetRefTime(ref)
		err = up.Refresh()
	}
	var out string
	if err == nil {
		var ti *metadata.TargetFiles
		ti, err = up.GetTargetInfo(target)
		if err == nil {
			out, _, err = up.DownloadTarget(ti, "", "")
		}
	}
	if out != "" {
		if b, e := os.ReadFile(out); e == nil {
			s := sha256.Sum256(b)
			r.Written = hex.EncodeToString(s[:]) == targetSHA
		}
	}
	if err != nil {
		r.Outcome, r.ErrType, r.Error = "REJECT", fmt.Sprintf("%T", errors.Unwrap(err)), err.Error()
		if r.ErrType == "<nil>" {
			r.ErrType = fmt.Sprintf("%T", err)
		}
	} else {
		r.Outcome = "ACCEPT"
	}
	r.Pass = (expected == "ACCEPT") == (r.Outcome == "ACCEPT") && (expected == "ACCEPT") == r.Written
	return r
}

func main() {
	dir, work := os.Args[1], os.Args[2]
	root15 := must(os.ReadFile(filepath.Join(dir, "15.root.json")))
	root16 := must(os.ReadFile(filepath.Join(dir, "16.root.json")))
	snap165 := must(os.ReadFile(filepath.Join(dir, "165.snapshot.json")))
	var ts struct {
		Signed struct {
			Expires time.Time `json:"expires"`
		} `json:"signed"`
	}
	must(nil, json.Unmarshal(must(os.ReadFile(filepath.Join(dir, "timestamp.json"))), &ts))
	ref, err := time.Parse(time.RFC3339, os.Args[3]) // pinned fixture time
	if err != nil {
		panic(err)
	}
	base := fixtures(dir)
	clone := func() map[string][]byte {
		m := map[string][]byte{}
		for k, v := range base {
			m[k] = v
		}
		return m
	}
	var res []result
	// Positive: trust root v15, update chain to v16, timestamp, snapshot, targets, target download.
	res = append(res, run(dir, work, "POS-01", "full update from root v15 and verified target", "ACCEPT", root15, clone(), ref))
	// Positive: valid cache reuse (second run reuses cached trusted metadata).
	res = append(res, run(dir, work, "POS-01", "valid cache reuse", "ACCEPT", root15, clone(), ref))
	res[len(res)-1].ID = "POS-02"
	// V05-07 rollback: newer-root slot serves a lower-version root.
	m := clone()
	m[metaURL+"/17.root.json"] = root15
	res = append(res, run(dir, work, "V05-07", "root rollback (v15 served as v17)", "REJECT", root16, m, ref))
	// V05-08 freeze: reference time after timestamp expiry with otherwise valid metadata.
	res = append(res, run(dir, work, "V05-08", "freeze (timestamp expired)", "REJECT", root15, clone(), ts.Signed.Expires.Add(time.Second)))
	// V05-09 replay: older signed snapshot served where timestamp requires v166.
	m = clone()
	m[metaURL+"/166.snapshot.json"] = snap165
	res = append(res, run(dir, work, "V05-09", "snapshot replay (v165 served for v166)", "REJECT", root15, m, ref))
	// V05-10 expiry: reference time after final root expiry.
	res = append(res, run(dir, work, "V05-10", "root expired", "REJECT", root15, clone(), time.Date(2027, 4, 22, 19, 27, 32, 0, time.UTC)))
	// V05-11 threshold: v16 root with only two of its signatures (threshold 3).
	var env map[string]json.RawMessage
	must(nil, json.Unmarshal(root16, &env))
	var sigs []json.RawMessage
	must(nil, json.Unmarshal(env["signatures"], &sigs))
	var kept []json.RawMessage
	for _, s := range sigs {
		if len(kept) < 2 && !bytes.Contains(s, []byte(`"sig": ""`)) && !bytes.Contains(s, []byte(`"sig":""`)) {
			kept = append(kept, s)
		}
	}
	env["signatures"] = must(json.Marshal(kept))
	m = clone()
	m[metaURL+"/16.root.json"] = must(json.Marshal(env))
	res = append(res, run(dir, work, "V05-11", "root threshold (2 of 3 required)", "REJECT", root15, m, ref))
	// V05-12 wrong target digest: same length, one byte changed.
	m = clone()
	k := targetsURL + "/" + targetSHA + "." + target
	bad := append([]byte(nil), m[k]...)
	i := bytes.IndexByte(bad, 'a')
	bad[i] = 'b'
	m[k] = bad
	res = append(res, run(dir, work, "V05-12", "wrong target digest (same length)", "REJECT", root15, m, ref))
	all := true
	for _, r := range res {
		all = all && r.Pass
	}
	out := map[string]any{"engine": "go-tuf/v2 v2.4.2 Updater (real), offline Fetcher", "ref_time": ref, "results": res, "all_pass": all,
		"note": strings.Join([]string{"no network", "TUF decisions unmodified"}, "; ")}
	b := must(json.MarshalIndent(out, "", " "))
	os.Stdout.Write(append(b, '\n'))
	if !all {
		os.Exit(1)
	}
}

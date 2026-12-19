// Command engines bounds regrading effects when evidence is unavailable.
package main

import (
	"encoding/json"
	"errors"
	"flag"
	"fmt"
	"math"
	"os"
	"slices"
)

type Row struct {
	Task, Identifier string
	Scores           map[string]float64
	Visible          []string
}
type Input struct {
	Old, New map[string]float64
	Rows     []Row
}
type Range struct {
	Lower float64 `json:"lower"`
	Upper float64 `json:"upper"`
}
type Effect struct {
	Recorded float64 `json:"recorded_change"`
	Feasible Range   `json:"feasible_change"`
}
type Criterion struct {
	Name           string  `json:"name"`
	Old            float64 `json:"old_share"`
	New            float64 `json:"new_share"`
	Change         Effect  `json:"contribution"`
	HiddenFraction float64 `json:"hidden_fraction"`
}
type Decision struct {
	Task    string `json:"task"`
	ID      string `json:"identifier"`
	Old     Range  `json:"old_score"`
	New     Range  `json:"new_score"`
	Change  Effect `json:"change"`
	Outcome string `json:"direction"`
}
type Report struct {
	Tasks       int               `json:"task_count"`
	Global      Effect            `json:"task_average"`
	TaskEffects map[string]Effect `json:"task_effects"`
	Criteria    []Criterion       `json:"attribution"`
	Decisions   []Decision        `json:"rows"`
	Priority    []string          `json:"evidence_priority"`
}

func (r *Range) add(v Range, scale float64) {
	r.Lower += scale * v.Lower
	r.Upper += scale * v.Upper
}
func (e *Effect) add(other Effect, weight float64) {
	e.Feasible.add(other.Feasible, weight)
	e.Recorded += other.Recorded * weight
}
func term(weight, score float64, visible bool) Effect {
	value := weight * score
	r := Effect{value, Range{value, value}}
	if !visible {
		r.Feasible = Range{math.Min(0, weight), math.Max(0, weight)}
	}
	return r
}
func direction(r Range, tol float64) string {
	switch {
	case r.Lower > tol:
		return "increase"
	case r.Upper < -tol:
		return "decrease"
	case r.Lower >= -tol && r.Upper <= tol:
		return "negligible"
	default:
		return "unresolved"
	}
}
func sorted(m map[string]float64) []string {
	keys := make([]string, 0, len(m))
	for k := range m {
		keys = append(keys, k)
	}
	slices.Sort(keys)
	return keys
}
func normalize(m map[string]float64) (map[string]float64, error) {
	var sum float64
	for _, k := range sorted(m) {
		if k == "" || !(m[k] > 0) {
			return nil, errors.New("criterion needs a name and a positive weight")
		}
		sum += m[k]
	}
	if sum == 0 || math.IsInf(sum, 0) {
		return nil, errors.New("invalid total rubric weight")
	}
	output := map[string]float64{}
	for k, v := range m {
		output[k] = v / sum
	}
	return output, nil
}
func analyze(data Input, tol float64) (Report, error) {
	if len(data.Rows) == 0 || !(tol >= 0 && tol <= 1) {
		return Report{}, errors.New("expected rows and tolerance in [0,1]")
	}
	a, err := normalize(data.Old)
	if err != nil {
		return Report{}, err
	}
	b, err := normalize(data.New)
	if err != nil {
		return Report{}, err
	}
	all := map[string]float64{}
	for k := range a {
		all[k] = 1
	}
	for k := range b {
		all[k] = 1
	}
	counts := map[string]int{}
	ids := map[[2]string]bool{}
	for _, row := range data.Rows {
		id := [2]string{row.Task, row.Identifier}
		if row.Task == "" || row.Identifier == "" || ids[id] {
			return Report{}, errors.New("duplicate or empty task identifier")
		}
		ids[id] = true
		counts[row.Task]++
	}
	r := Report{Tasks: len(counts), TaskEffects: map[string]Effect{}, Priority: []string{}}
	for _, k := range sorted(all) {
		r.Criteria = append(r.Criteria, Criterion{Name: k, Old: a[k], New: b[k]})
	}
	for _, row := range data.Rows {
		visible := map[string]bool{}
		for _, k := range row.Visible {
			if visible[k] || all[k] == 0 {
				return Report{}, fmt.Errorf("unknown or repeated visible criterion %q", k)
			}
			visible[k] = true
		}
		d := Decision{Task: row.Task, ID: row.Identifier}
		within := 1 / float64(counts[row.Task])
		weight := within / float64(r.Tasks)
		for i := range r.Criteria {
			c := &r.Criteria[i]
			score, ok := row.Scores[c.Name]
			if !ok || !(score >= 0 && score <= 1) {
				return Report{}, fmt.Errorf("missing or invalid score for %s", c.Name)
			}
			seen := visible[c.Name]
			d.Old.add(term(c.Old, score, seen).Feasible, 1)
			d.New.add(term(c.New, score, seen).Feasible, 1)
			// The same latent score enters both rubrics. Bound its signed
			// contribution once to avoid impossible combinations of endpoints.
			contribution := term(c.New-c.Old, score, seen)
			d.Change.add(contribution, 1)
			c.Change.add(contribution, weight)
			if !seen {
				c.HiddenFraction += weight
			}
		}
		d.Outcome = direction(d.Change.Feasible, tol)
		r.Decisions = append(r.Decisions, d)
		v := r.TaskEffects[row.Task]
		v.add(d.Change, within)
		r.TaskEffects[row.Task] = v
		r.Global.add(d.Change, weight)
	}
	widths := map[string]float64{}
	for _, c := range r.Criteria {
		width := c.Change.Feasible.Upper - c.Change.Feasible.Lower
		if width > 0 {
			r.Priority = append(r.Priority, c.Name)
			widths[c.Name] = width
		}
	}
	slices.SortStableFunc(r.Priority, func(a, b string) int {
		if widths[a] > widths[b] {
			return -1
		}
		if widths[a] < widths[b] {
			return 1
		}
		return 0
	})
	return r, nil
}
func run() error {
	tol := flag.Float64("tolerance", 1e-10, "smallest practically meaningful score change")
	flag.Parse()
	var data Input
	if err := json.NewDecoder(os.Stdin).Decode(&data); err != nil {
		return err
	}
	report, err := analyze(data, *tol)
	if err != nil {
		return err
	}
	enc := json.NewEncoder(os.Stdout)
	enc.SetIndent("", "  ")
	return enc.Encode(report)
}
func main() {
	if err := run(); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}

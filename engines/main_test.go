package main

import (
	"math"
	"testing"
)

func toy() Input {
	return Input{map[string]float64{"a": 1, "b": 1}, map[string]float64{"b": 3, "c": 1}, []Row{{"one", "a", map[string]float64{"a": 1, "b": .5, "c": 0}, []string{"a"}}}}
}
func TestBoundsByEnumeration(t *testing.T) {
	d := toy()
	r, err := analyze(d, 0)
	if err != nil {
		t.Fatal(err)
	}
	var lo, hi = math.Inf(1), math.Inf(-1)
	for b := 0; b <= 1; b++ {
		for c := 0; c <= 1; c++ {
			delta := float64(3*b+c)/4 - float64(1+b)/2
			lo = math.Min(lo, delta)
			hi = math.Max(hi, delta)
		}
	}
	if r.Global.Feasible != (Range{lo, hi}) {
		t.Fatal(r)
	}
}
func TestCancellation(t *testing.T) {
	d := toy()
	d.New = d.Old
	d.Rows[0].Visible = nil
	r, err := analyze(d, 0)
	if err != nil || r.Global.Feasible != (Range{}) || len(r.Priority) != 0 {
		t.Fatal(r, err)
	}
}
func TestWeighting(t *testing.T) {
	d := toy()
	d.Rows = append(d.Rows, Row{"two", "a", map[string]float64{"a": 0, "b": 1, "c": 1}, nil}, Row{"two", "b", map[string]float64{"a": 0, "b": 1, "c": 1}, nil})
	r, err := analyze(d, 0)
	if err != nil || r.Global.Recorded != .0625 {
		t.Fatal(r, err)
	}
	var total Effect
	for _, c := range r.Criteria {
		total.add(c.Change, 1)
	}
	if total != r.Global {
		t.Fatal(total, r.Global)
	}
}
func TestInvalidVisibility(t *testing.T) {
	d := toy()
	d.Rows[0].Visible = []string{"a", "a"}
	if _, err := analyze(d, 0); err == nil {
		t.Fatal("accepted repeated evidence")
	}
}

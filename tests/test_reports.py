import unittest

from evaluator.reports import parse_jacoco, parse_pit

JACOCO = """<report name="x"><package name="p003"><class name="p003/Solution">
<method name="f"><counter type="LINE" missed="9" covered="9"/></method>
<counter type="LINE" missed="1" covered="3"/>
<counter type="BRANCH" missed="0" covered="4"/></class>
<class name="p003/Helper"><counter type="LINE" missed="5" covered="0"/></class>
</package></report>"""

PIT = """<mutations>
<mutation detected='true' status='KILLED'><mutatedClass>p003.Solution</mutatedClass>
<mutatedMethod>f</mutatedMethod><lineNumber>2</lineNumber>
<mutator>org.x.MathMutator</mutator><description>a</description></mutation>
<mutation detected='true' status='TIMED_OUT'><mutatedClass>p003.Solution</mutatedClass>
<mutatedMethod>f</mutatedMethod><lineNumber>2</lineNumber>
<mutator>org.x.MathMutator</mutator><description>b</description></mutation>
<mutation detected='false' status='SURVIVED'><mutatedClass>p003.Solution</mutatedClass>
<mutatedMethod>f</mutatedMethod><lineNumber>1</lineNumber>
<mutator>org.x.BoundaryMutator</mutator><description>c</description></mutation>
<mutation detected='false' status='NO_COVERAGE'><mutatedClass>p126.Solution</mutatedClass>
<mutatedMethod>f</mutatedMethod><lineNumber>1</lineNumber>
<mutator>org.x.BoundaryMutator</mutator><description>d</description></mutation>
</mutations>"""


class ReportsTest(unittest.TestCase):
    def test_coverage_uses_class_totals_of_solution_only(self):
        self.assertEqual(
            parse_jacoco(JACOCO),
            {"p003": {"line": {"covered": 3, "total": 4}, "branch": {"covered": 4, "total": 4}}},
        )

    def test_class_without_branches_reports_zero_total(self):
        xml = '<report><package name="p1"><class name="p1/Solution">' \
              '<counter type="LINE" missed="0" covered="1"/></class></package></report>'
        self.assertEqual(parse_jacoco(xml)["p1"]["branch"], {"covered": 0, "total": 0})

    def test_mutants_are_grouped_by_problem_and_timeouts_count_as_killed(self):
        mutants = parse_pit(PIT)
        self.assertEqual([m["killed"] for m in mutants["p003"]], [True, True, False])
        self.assertEqual([m["killed"] for m in mutants["p126"]], [False])
        self.assertEqual(mutants["p003"][2]["mutator"], "BoundaryMutator")
        self.assertEqual(mutants["p003"][2]["line"], 1)

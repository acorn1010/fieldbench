"""Check case ordering, saved plans, serial timing and cleanup on a host failure."""

from unittest import TestCase, mock

from field import runner
import case_workers


def job(size=32):
    return {"speed": False, "rounds": 0, "answers": [], "cases": list(range(size))}


class Workers(TestCase):
    def test_untimed_answers_include_saves_and_failures_in_input_order(self):
        source = """
        function solve(cash) {
          if (cash === 17001) {
            return [[1, 99, 0]]
          }
          if (cash === 17002) {
            throw new Error("deliberate")
          }
          submit([])
          return []
        }
        """
        levels = [[17000 + n, [], 4, 0] for n in range(7)]
        serial = runner.grade("rail", source, levels)
        with case_workers.case_workers(3):
            grouped = runner.grade("rail", source, levels)
        self.assertEqual(grouped, serial)
        self.assertEqual(grouped["errors"][:3], [None, "action", "exception"])
        self.assertEqual(grouped["saves"][:3], [1, 0, 0])

    def test_timing_and_one_worker_keep_original_call(self):
        with mock.patch.object(runner, "run_guest") as run, mock.patch.object(case_workers, "split_cases") as split:
            for workers, args in [(6, {**job(), "speed": True, "rounds": 7}), (1, job()), (3, job(1))]:
                with case_workers.case_workers(workers):
                    self.assertIs(runner.run_guest(args), run.return_value)
                    run.assert_called_with(args)
                self.assertIs(runner.run_guest, run)
            split.assert_not_called()

    @mock.patch("case_workers.subprocess.Popen")
    def test_order_and_matching_metadata(self, spawn):
        def run(process, part):
            return {"results": part["cases"], "trials": [], "stats": {"tokens": 456}}

        for n in (12, 32):
            for count in (3, 6):
                with mock.patch.object(case_workers, "run_group", side_effect=run) as group:
                    with case_workers.case_workers(count):
                        self.assertEqual(runner.run_guest(job(n))["results"], list(range(n)))
                    self.assertEqual(group.call_count, count)
                    self.assertEqual(max(len(c.args[1]["cases"]) for c in group.call_args_list), (n + count - 1) // count)

    @mock.patch("case_workers.subprocess.Popen")
    def test_host_failure_stops_all_and_restores_original(self, spawn):
        procs = [mock.Mock() for _ in range(3)]
        for p in procs:
            p.poll.return_value = None
        spawn.side_effect = procs
        original = runner.run_guest
        with mock.patch.object(case_workers, "run_group", side_effect=RuntimeError("host stop")):
            with self.assertRaisesRegex(RuntimeError, "host stop"), case_workers.case_workers(3):
                runner.run_guest(job())
        self.assertIs(runner.run_guest, original)
        for p in procs:
            p.kill.assert_called_once()
            p.wait.assert_called_once()

    def test_rejects_bad_count_and_short_output(self):
        for n in (0, -1, 7, True, 1.5):
            with self.assertRaises(ValueError), case_workers.case_workers(n):
                self.fail("Opened a group without a valid count")
        process = mock.Mock(returncode=0)
        process.communicate.return_value = ('{"results":[],"trials":[]}', "")
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            case_workers.run_group(process, job())

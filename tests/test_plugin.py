def test_pytest_runs_every_case_in_a_trail_file(pytester):
    pytester.makepyfile(shop_agent="""
        from tooltrail import Recorder

        def lookup(order_id):
            return "shipped"

        def run(text):
            rec = Recorder()
            status = rec.tool(lookup)("ORD-1")
            return rec.result(f"Your order is {status}")
    """)
    pytester.makefile(".trail.yaml", shop="""
        name: shop
        agent: shop_agent:run
        cases:
          - id: status
            input: Where is my order?
            expect:
              tools_called: [lookup]
              output_contains: [shipped]
          - id: wrong-word
            input: Where is my order?
            expect:
              output_contains: [delivered]
    """)
    result = pytester.runpytest("-v")
    result.assert_outcomes(passed=1, failed=1)
    result.stdout.fnmatch_lines(["*output_contains: delivered*"])

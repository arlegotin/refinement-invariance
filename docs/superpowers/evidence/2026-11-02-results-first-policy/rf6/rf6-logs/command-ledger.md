Every gate uses PYTHONDONTWRITEBYTECODE=1 and OPENBLAS_NUM_THREADS=OMP_NUM_THREADS=MKL_NUM_THREADS=VECLIB_MAXIMUM_THREADS=NUMEXPR_NUM_THREADS=1. Raw logs and JSON metadata retain full source/test before/after maps. Actual unittest exits are reported; the harness exit is not substituted.

### green-01

`.venv/bin/python -m unittest tests.test_trajectory_planning -v`

attempted GREEN failure; tests=5; exit=1; unittest=10.107s; wall=10.756365s; stable=True; source digest `c9a0a8a789b5c4339883ca7d861cb050a56785806103dcb031dc1ac593a4f126`.

### green-02

`.venv/bin/python -m unittest tests.test_trajectory_planning.TrajectoryPlanningTests.test_owned_pilot_chain_is_immutable_and_cold -v`

passed; tests=1; exit=0; unittest=125.422s; wall=126.327756s; stable=True; source digest `a740acb39eafc90b8b27fd021943f5ac9831465d4d6221b5ab9985737017e189`.

### green-03

`.venv/bin/python -m unittest tests.test_trajectory_planning.TrajectoryPlanningTests.test_new_seal_requires_provision_and_rejected_closure_is_atomic tests.test_trajectory_planning.TrajectoryPlanningTests.test_every_linked_replica_qualifies_parent -v`

passed; tests=2; exit=0; unittest=8.265s; wall=9.617029s; stable=True; source digest `630377253d5540cf1122afb381da15d4b5318366993bc631566109b03cce3151`.

### green-04

`.venv/bin/python -m unittest tests.test_trajectory_protocol.ProvisionV2AdmissionTests tests.test_trajectory_planning.TrajectoryPlanningTests.test_every_linked_replica_qualifies_parent tests.test_trajectory_planning.TrajectoryPlanningTests.test_new_seal_requires_provision_and_rejected_closure_is_atomic tests.test_results_first_execution tests.test_trajectory_report_read tests.test_trajectory_execution_recovery.HistoricalAdmissionClosureTests -v`

attempted GREEN failure; tests=68; exit=1; unittest=152.752s; wall=153.512118s; stable=True; source digest `898b64575595c1822f37e5da897aaf6fc63eefbfd9de18af116f7221fc973288`.

### green-05

`.venv/bin/python -m unittest tests.test_trajectory_planning.TrajectoryPlanningTests.test_fixture_seal_forecast_present_pilot_and_public_oracle_boundary tests.test_results_first_execution.ResultsFirstExecutionTests.test_null_provision_and_mismatched_stage_authority_remain_closed tests.test_trajectory_planning.TrajectoryPlanningTests.test_every_linked_replica_qualifies_parent tests.test_trajectory_protocol.ProvisionV2AdmissionTests -v`

passed; tests=4; exit=0; unittest=7.803s; wall=8.445602s; stable=True; source digest `b3de089070a8942b79bb4f2cdb736be40f595d8a33fa3882fa782601d5d90daa`.

### green-06

`.venv/bin/python -m unittest tests.test_trajectory_planning.TrajectoryPlanningTests.test_finalized_pilot_closure_cycle_and_plain_then_typed_seal tests.test_trajectory_planning.TrajectoryPlanningTests.test_new_seal_requires_provision_and_rejected_closure_is_atomic -v`

passed; tests=2; exit=0; unittest=22.213s; wall=22.905309s; stable=True; source digest `d957178093ad86e8376521c4306d0b38126c3a6be862ccabd76babf46231e26d`.

### green-07

`.venv/bin/python -m unittest tests.test_trajectory_planning.TrajectoryPlanningTests.test_owned_selection_retains_every_competitor_and_pair tests.test_trajectory_planning.TrajectoryPlanningTests.test_finalized_pilot_closure_cycle_and_plain_then_typed_seal tests.test_trajectory_planning.TrajectoryPlanningTests.test_new_seal_requires_provision_and_rejected_closure_is_atomic -v`

passed; tests=3; exit=0; unittest=290.235s; wall=291.062261s; stable=True; source digest `e7b70c7a2d2066a65e798d4308323d5b4d2dff7014883594e3d096772f5ddb32`.

### green-08

`.venv/bin/python -m unittest tests.test_trajectory_planning.TrajectoryPlanningTests.test_finalized_pilot_closure_cycle_and_plain_then_typed_seal tests.test_trajectory_planning.TrajectoryPlanningTests.test_every_linked_replica_qualifies_parent tests.test_trajectory_planning.TrajectoryPlanningTests.test_new_seal_requires_provision_and_rejected_closure_is_atomic -v`

passed; tests=3; exit=0; unittest=54.007s; wall=54.719147s; stable=True; source digest `d03afefad53c0bcba661ca8448f36b8ca8eefd81673826cccbeba779b5842c12`.

### green-affected-02

`.venv/bin/python -m unittest tests.test_results_first_execution tests.test_trajectory_report_read tests.test_trajectory_execution_recovery.HistoricalAdmissionClosureTests tests.test_trajectories tests.test_trajectory_tasks tests.test_execution_policy tests.test_trajectory_reporting -v`

attempted GREEN failure; tests=142; exit=1; unittest=294.368s; wall=295.101523s; stable=True; source digest `d03afefad53c0bcba661ca8448f36b8ca8eefd81673826cccbeba779b5842c12`.

### green-base-02

`.venv/bin/python -m unittest tests.test_trajectory_planning tests.test_trajectory_config tests.test_trajectory_protocol tests.test_trajectory_analysis -v`

administratively interrupted; tests=None; exit=-2; unittest=Nones; wall=50.469317s; stable=True; source digest `d957178093ad86e8376521c4306d0b38126c3a6be862ccabd76babf46231e26d`.

### green-base-03

`.venv/bin/python -m unittest tests.test_trajectory_planning tests.test_trajectory_config tests.test_trajectory_protocol tests.test_trajectory_analysis -v`

passed; tests=80; exit=0; unittest=545.801s; wall=546.548301s; stable=True; source digest `e7b70c7a2d2066a65e798d4308323d5b4d2dff7014883594e3d096772f5ddb32`.

### green-base

`.venv/bin/python -m unittest tests.test_trajectory_planning tests.test_trajectory_config tests.test_trajectory_protocol tests.test_trajectory_analysis -v`

administratively interrupted; tests=None; exit=-2; unittest=Nones; wall=414.834288s; stable=True; source digest `233b96c1a5c31f03ccbc21409cc1e51bbc96caa69719ba22e0fa5dcf26df12f1`.

### green-policy-01

`.venv/bin/python -m unittest tests.test_execution_policy -v`

passed; tests=10; exit=0; unittest=1.188s; wall=1.402764s; stable=True; source digest `b065cff35179488f8b3d3dbad47098b53d7eb29456ebed25cb39e7ed79a547c9`.

### red-01

`.venv/bin/python -m unittest tests.test_trajectory_planning tests.test_trajectory_config tests.test_trajectory_protocol tests.test_trajectory_analysis -v`

expected RED failure; tests=74; exit=1; unittest=68.042s; wall=68.655321s; stable=True; source digest `422090a9f1ffbf901782046dd92fe8a6271f418c8e0c08c5bf9456bf08964ef3`.

### red-02

`.venv/bin/python -m unittest tests.test_trajectory_planning.TrajectoryPlanningTests.test_owned_selection_retains_every_competitor_and_pair tests.test_trajectory_planning.TrajectoryPlanningTests.test_pilot_owner_binding_rejects_nested_foreign_and_resets tests.test_trajectory_planning.TrajectoryPlanningTests.test_every_linked_replica_qualifies_parent -v`

passed supplementary coverage (historical red filename); tests=3; exit=0; unittest=248.547s; wall=249.878135s; stable=True; source digest `a113bc0b45cfba8b58c21b5f1a23c51ecd2b21a31a753ec1395d9c77a1ad8393`.

### red-03

`.venv/bin/python -m unittest tests.test_trajectory_planning.TrajectoryPlanningTests.test_new_seal_requires_provision_and_rejected_closure_is_atomic tests.test_trajectory_planning.TrajectoryPlanningTests.test_unadmitted_or_tampered_expansion_rejects_before_rng -v`

expected RED failure; tests=2; exit=1; unittest=0.246s; wall=0.911698s; stable=True; source digest `4294c7716230c12e9e53e2cd6a4f1f71dd52da5f688cc705af2ab6dbc67ec183`.

### red-04

`.venv/bin/python -m unittest tests.test_trajectory_planning.TrajectoryPlanningTests.test_new_seal_requires_provision_and_rejected_closure_is_atomic -v`

expected RED failure; tests=1; exit=1; unittest=0.566s; wall=1.251930s; stable=True; source digest `16fea3e540ce63e12fe161f7ebe829971597a7dc670f4e7201f414a6de4ef2c8`.

### red-05

`.venv/bin/python -m unittest tests.test_trajectory_protocol.ProvisionV2AdmissionTests -v`

expected RED failure; tests=1; exit=1; unittest=0.102s; wall=0.768751s; stable=True; source digest `e6ba3b30abd9ec7a211f85587160d76117b00ce19ccaeeec108d5679702b711c`.

### red-06

`.venv/bin/python -m unittest tests.test_trajectory_planning.TrajectoryPlanningTests.test_fixture_seal_forecast_present_pilot_and_public_oracle_boundary tests.test_results_first_execution.ResultsFirstExecutionTests.test_null_provision_and_mismatched_stage_authority_remain_closed -v`

expected RED failure; tests=2; exit=1; unittest=0.663s; wall=1.314509s; stable=True; source digest `0a3886903c89fcdadf5af249b419ba7ffe84f8db6a848828ac178d739407b49f`.

### red-07

`.venv/bin/python -m unittest tests.test_trajectory_planning.TrajectoryPlanningTests.test_finalized_pilot_closure_cycle_and_plain_then_typed_seal -v`

expected RED failure; tests=1; exit=1; unittest=30.419s; wall=31.227674s; stable=True; source digest `0deaa34a51cc0700c370b5e8d79ae04998d74f1b1e5b1702d57b4797a9644883`.

### red-08

`.venv/bin/python -m unittest tests.test_trajectory_planning.TrajectoryPlanningTests.test_owned_selection_retains_every_competitor_and_pair -v`

expected RED failure; tests=1; exit=1; unittest=247.384s; wall=248.799974s; stable=True; source digest `b287c3f1e381d330175c551884df8be1b0745a27ffd55bdc519c2e91b88574ee`.

### red-09

`.venv/bin/python -m unittest tests.test_trajectory_planning.TrajectoryPlanningTests.test_finalized_pilot_closure_cycle_and_plain_then_typed_seal tests.test_trajectory_planning.TrajectoryPlanningTests.test_every_linked_replica_qualifies_parent -v`

expected RED failure; tests=2; exit=1; unittest=48.484s; wall=49.324782s; stable=True; source digest `b23ef4166b00197d67fae1c18cf328df7369a685ea25d245aab8a5299915fd77`.


# Circadian tracer audit: postgres__postgres

> Contains short excerpts from another open-source project under its own license. See [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).

20 traced pairs drawn at random (seed 2029, `--max-fixes 400`) from 78 traced pairs, at most one per fix commit.

A pair says: the **fix** changed lines that the **origin** commit wrote, so the origin is counted as having "later needed a fix". For each pair, look at the origin's lines and the fix's change, then tick exactly one box with `[x]`. Mark "real bug origin" only if the origin plausibly introduced the bug the fix repairs. Mark "not a bug origin" if the fix is not a bug fix, or the origin only moved, renamed or reformatted the lines. Use "can't tell" freely. Then run `python3 -m circadian audit-score <this file>`.
Run `python3 -m circadian ...` commands from inside the circadian folder (the one that contains the `circadian` package).

## 1

- Origin: `cb298616463d` Widen Object ID counter to 8 bytes (2026-09-10)
- Fix: `054c1c3e650b` Fix pg_stat_progress_cluster command reporting for unprivileged users (2026-09-10)
- File: `src/include/catalog/catversion.h`

Blamed lines as they were in the origin (line number in the fix's parent):

~~~text
60: #define CATALOG_VERSION_NO	202609101
~~~

The fix's change around those lines:

~~~diff
@@ -58,5 +58,5 @@
 
 /*							yyyymmddN */
-#define CATALOG_VERSION_NO	202609101
+#define CATALOG_VERSION_NO	202609102
 
 #endif
~~~

Verdict: [ ] real bug origin  [x] not a bug origin  [ ] can't tell
Reason: Blamed line is only the catversion bump; the origin did not cause the pg_stat_progress_cluster bug.

## 2

- Origin: `b1f106c80cbe` Revert SQL Property Graph Queries (SQL/PGQ) (2026-09-07)
- Fix: `5b23669ea344` Fix use-after-free issues due to drop of portals being set up (2026-11-09)
- File: `src/test/regress/parallel_schedule`

Blamed lines as they were in the origin (line number in the fix's parent):

~~~text
105: test: select_views portals_p2 foreign_key dependency guc bitmapops combocid tsearch tsdicts foreign_data window xmlmap functional_deps advisory_lock indirect_toast equivclass stats_rewrite
~~~

The fix's change around those lines:

~~~diff
@@ -103,5 +103,5 @@ test: publication subscription
 # select_views depends on create_view
 # ----------
-test: select_views portals_p2 foreign_key dependency guc bitmapops combocid tsearch tsdicts foreign_data window xmlmap functional_deps advisory_lock indirect_toast equivclass stats_rewrite
+test: select_views portals_p2 portals_inflight foreign_key dependency guc bitmapops combocid tsearch tsdicts foreign_data window xmlmap functional_deps advisory_lock indirect_toast equivclass stats_rewrite
 
 # ----------
~~~

Verdict: [ ] real bug origin  [x] not a bug origin  [ ] can't tell
Reason: Origin is a revert that rewrote the test schedule line; the fix only adds a new test to it.

## 3

- Origin: `ac460a144ac2` Check for missing dependencies on types (2026-11-09)
- Fix: `3b60740cc25e` Fix composite type dependency check for index expressions (2026-11-26)
- File: `src/backend/commands/tablecmds.c`

Blamed lines as they were in the origin (line number in the fix's parent):

~~~text
7415: 						 * find_missing_composite_type_dependencies().
~~~

The fix's change around those lines:

~~~diff
@@ -7393,41 +7405,8 @@ check_composite_type_dependency(ObjectAddress *depobj, Oid typeOid,
 						elog(ERROR, "cache lookup failed for partition key of relation %u",
 							 RelationGetRelid(rel));
-					partexprs = (List *)
-						get_node_tree_attr(PARTRELID, catalog_tup,
+					expr = get_node_tree_attr(PARTRELID, catalog_tup,
 											  Anum_pg_partitioned_table_partexprs);
-					foreach(lc, partexprs)
-					{
-						Node	   *partexpr = lfirst(lc);
-
-						/*
-						 * Check if it's the PARTITION BY's return type.
-						 *
-						 * (This could be allowed as long as the table has no
-						 * partitions.  The problem really only arises from
-						 * the partition bounds stored in the 'relpartbound'
-						 * of the partitions.  But it's not worth
-						 * distinguishing that case.)
-						 *
-						 * We had a gap in our dependency tracking in the
-						 * past, and didn't record a pg_depend entry for
-						 * these.  Any missing dependencies not caught here
-						 * are handled by
-						 * find_missing_composite_type_dependencies().
... (19 more lines not shown)
~~~

Verdict: [ ] real bug origin  [x] not a bug origin  [ ] can't tell
Reason: Blamed line is a comment in the PARTITION BY block, simplified as a side effect; the index-expression bug was not introduced by this origin.

## 4

- Origin: `61aa17b92eab` Fix optional-argument handling in in-tree getopt_long(). (2026-09-11)
- Fix: `237176b79515` Fix option argument lookup in in-tree getopt_long(). (2026-09-11)
- File: `src/port/getopt_long.c`

Blamed lines as they were in the origin (line number in the fix's parent):

~~~text
142: 						else if (optind < argc - 1)
~~~

The fix's change around those lines:

~~~diff
@@ -140,5 +140,5 @@ retry:
 						else if (has_arg == optional_argument)
 							optarg = NULL;
-						else if (optind < argc - 1)
+						else if (optind < nonopt_start - 1)
 						{
 							optind++;
~~~

Verdict: [ ] real bug origin  [x] not a bug origin  [ ] can't tell
Reason: Fix message says the argc-1 lookup was an oversight in 411b720343; the origin only reshaped that line.

## 5

- Origin: `f8ab6c622466` Don't attempt to upgrade bpchar indexes from versions before 14. (2026-10-06)
- Fix: `68af68ac691f` Fix cross-version upgrade tests for commits 0497318e4 et al. (2026-10-20)
- File: `src/test/perl/PostgreSQL/Test/AdjustUpgrade.pm`

Blamed lines as they were in the origin (line number in the fix's parent):

~~~text
115: 	# We can no longer upgrade bpchar indexes that claim deduplication ability
116: 	# (amcheck will complain about them), so drop them if source is pre-v14.
117: 	if ($old_version < 14)
118: 	{
119: 		if ($dbnames{"regression"})
122: 					'drop index if exists public.hslot_hubname',
123: 					'drop index if exists public.hslot_name',
124: 					'drop index if exists public.hub_name',
125: 					'drop index if exists public.iface_name',
126: 					'drop index if exists public.phone_name',
127: 					'drop index if exists public.pline_name',
128: 					'drop index if exists public.pslot_name',
129: 					'drop index if exists public.room_rno',
130: 					'drop index if exists public.wslot_name');
131: 		}
132: 	}
133: 
~~~

The fix's change around those lines:

~~~diff
@@ -113,23 +113,4 @@ sub adjust_database_contents
 	}
 
-	# We can no longer upgrade bpchar indexes that claim deduplication ability
-	# (amcheck will complain about them), so drop them if source is pre-v14.
-	if ($old_version < 14)
-	{
-		if ($dbnames{"regression"})
-		{
-			_add_st($result, 'regression',
-					'drop index if exists public.hslot_hubname',
-					'drop index if exists public.hslot_name',
-					'drop index if exists public.hub_name',
-					'drop index if exists public.iface_name',
-					'drop index if exists public.phone_name',
-					'drop index if exists public.pline_name',
-					'drop index if exists public.pslot_name',
-					'drop index if exists public.room_rno',
-					'drop index if exists public.wslot_name');
-		}
-	}
-
 	# refint was removed in v20
 	if ($old_version < 20)
~~~

Verdict: [ ] real bug origin  [x] not a bug origin  [ ] can't tell
Reason: Fix only moves this stanza to a better place (per its message); the drop logic itself was not wrong.

## 6

- Origin: `7164dcb66532` Fix heap_update() ignoring TABLE_UPDATE_NO_LOGICAL for TOAST tuples. (2026-09-11)
- Fix: `3a3524e9acf4` Fix logical decoding to ignore updates without a new tuple. (2026-09-11)
- File: `src/test/modules/injection_points/expected/repack_decode.out`

Blamed lines as they were in the origin (line number in the fix's parent):

~~~text
29:     9
~~~

The fix's change around those lines:

~~~diff
@@ -27,5 +27,51 @@ step s1_decode:
 count
 -----
-    9
+    8
+(1 row)
+
+injection_points_detach
+-----------------------
+                       
+(1 row)
+
+pg_drop_replication_slot
+------------------------
+                        
+(1 row)
+
+
+starting permutation: s1_wait_before_lock s2_short_change s2_wakeup_before_lock s1_decode_updates
+injection_points_attach
+-----------------------
+                       
+(1 row)
+
+step s1_wait_before_lock: 
... (28 more lines not shown)
~~~

Verdict: [ ] real bug origin  [x] not a bug origin  [ ] can't tell
Reason: Origin added a test whose expected count recorded existing decoding behavior; the bug is in decoding code, not these lines.

## 7

- Origin: `51c43a5dbd86` Use safer allocation routines in more places of the tree (2026-08-17)
- Fix: `f9fc9a78a365` Fix -Wshadow=local warnings (2026-09-08)
- File: `src/backend/utils/cache/inval.c`

Blamed lines as they were in the origin (line number in the fix's parent):

~~~text
1103: 	*msgs = msgarray = palloc_array(SharedInvalidationMessage, nummsgs);
~~~

The fix's change around those lines:

~~~diff
@@ -1101,5 +1101,5 @@ inplaceGetInvalidationMessages(SharedInvalidationMessage **msgs,
 	*RelcacheInitFileInval = inplaceInvalInfo->RelcacheInitFileInval;
 	nummsgs = NumMessagesInGroup(&inplaceInvalInfo->CurrentCmdInvalidMsgs);
-	*msgs = msgarray = palloc_array(SharedInvalidationMessage, nummsgs);
+	*invalmsgs = msgarray = palloc_array(SharedInvalidationMessage, nummsgs);
 
 	nmsgs = 0;
~~~

Verdict: [ ] real bug origin  [x] not a bug origin  [ ] can't tell
Reason: -Wshadow warning cleanup (variable rename), not a bug fix.

## 8

- Origin: `1b5dd3a24a48` Fix incorrect reinit of run-time pruning for EPQ rechecks (2026-10-09)
- Fix: `73e69062c120` Fix EPQ run-time pruning using the parent's PARAM_EXEC values (2026-10-15)
- File: `src/include/executor/execPartition.h`

Blamed lines as they were in the origin (line number in the fix's parent):

~~~text
116:  * initialized			true if InitExecPartitionPruneContexts has been called
117:  *						on this PartitionPruneState
131: 	bool		initialized;
~~~

The fix's change around those lines:

~~~diff
@@ -114,6 +114,4 @@ typedef struct PartitionPruningData
  * do_exec_prune		true if pruning should be performed during
  *						executor run (at any hierarchy level).
- * initialized			true if InitExecPartitionPruneContexts has been called
- *						on this PartitionPruneState
  * num_partprunedata	Number of items in "partprunedata" array.
  * partprunedata		Array of PartitionPruningData pointers for the plan's
@@ -129,5 +127,4 @@ typedef struct PartitionPruneState
 	bool		do_initial_prune;
 	bool		do_exec_prune;
-	bool		initialized;
 	int			num_partprunedata;
 	PartitionPruningData *partprunedata[FLEXIBLE_ARRAY_MEMBER];
~~~

Verdict: [ ] real bug origin  [x] not a bug origin  [ ] can't tell
Reason: Bug comes from 8741e48e5 sharing prune states; the origin's initialized field is just removed as no longer needed.

## 9

- Origin: `c11eb5de01ba` Reduce log verbosity during prepared transaction recovery (2026-10-29)
- Fix: `d242d82fc482` Fix twophase recovery log matching with verbose logs (2026-10-30)
- File: `src/test/recovery/t/009_twophase.pl`

Blamed lines as they were in the origin (line number in the fix's parent):

~~~text
45: 	log_unlike => [qr/LOG:  recovered \d+ prepared transaction/]);
90: 	log_like => qr/LOG:  recovered 2 prepared transactions\r?$/m,
91: 	log_unlike => qr/LOG:  recovering prepared transaction /);
247: 	log_like => [qr/LOG:  recovered 1 prepared transaction\r?$/m],
248: 	log_unlike => [qr/LOG:  recovering prepared transaction /]);
~~~

The fix's change around those lines:

~~~diff
@@ -43,5 +43,6 @@ $node_london->log_check(
 	'No prepared transactions at startup',
 	0,
-	log_unlike => [qr/LOG:  recovered \d+ prepared transaction/]);
+	log_unlike =>
+	  [qr/LOG:  (?:[A-Z0-9]{5}: )?recovered \d+ prepared transaction/]);
 $node_london->backup('london_backup');
 
@@ -88,6 +89,8 @@ $cur_primary->psql(
 	PREPARE TRANSACTION 'xact_009_2';");
 $cur_primary->restart(
-	log_like => qr/LOG:  recovered 2 prepared transactions\r?$/m,
-	log_unlike => qr/LOG:  recovering prepared transaction /);
+	log_like =>
+	  qr/LOG:  (?:[A-Z0-9]{5}: )?recovered 2 prepared transactions\r?$/m,
+	log_unlike =>
+	  qr/LOG:  (?:[A-Z0-9]{5}: )?recovering prepared transaction /);
 
 $psql_rc = $cur_primary->psql('postgres', "COMMIT PREPARED 'xact_009_1'");
@@ -245,6 +248,8 @@ $cur_primary->log_check(
 	'Prepared transaction recovery logging after promotion',
 	$log_offset,
-	log_like => [qr/LOG:  recovered 1 prepared transaction\r?$/m],
-	log_unlike => [qr/LOG:  recovering prepared transaction /]);
+	log_like =>
... (5 more lines not shown)
~~~

Verdict: [x] real bug origin  [ ] not a bug origin  [ ] can't tell
Reason: Origin added log regexes that break when log_error_verbosity adds SQLSTATE; fix repairs that test bug.

## 10

- Origin: `79b101486c1d` Export subxip[] for snapshots taken during recovery. (2026-08-26)
- Fix: `534db08f9728` Fix lack of message pluralization (2026-09-03)
- File: `src/backend/utils/time/snapmgr.c`

Blamed lines as they were in the origin (line number in the fix's parent):

~~~text
1177: 				 errmsg("cannot export snapshot with %d running transaction IDs",
1179: 				 errdetail("A snapshot taken during recovery is exported with every transaction ID that it treats as running, and at most %d can be stored.",
~~~

The fix's change around those lines:

~~~diff
@@ -1175,7 +1175,16 @@ ExportSnapshot(Snapshot snapshot)
 		ereport(ERROR,
 				(errcode(ERRCODE_PROGRAM_LIMIT_EXCEEDED),
-				 errmsg("cannot export snapshot with %d running transaction IDs",
+				 errmsg_plural("cannot export snapshot with %d running transaction ID",
+							   "cannot export snapshot with %d running transaction IDs",
+							   snapshot->subxcnt + nchildren,
 							   snapshot->subxcnt + nchildren),
-				 errdetail("A snapshot taken during recovery is exported with every transaction ID that it treats as running, and at most %d can be stored.",
+
+		/*
+		 * The singular and plural strings below are identical in English but
+		 * could differ in translations.
+		 */
+				 errdetail_plural("A snapshot taken during recovery is exported with every transaction ID that it treats as running, and at most %d can be stored.",
+								  "A snapshot taken during recovery is exported with every transaction ID that it treats as running, and at most %d can be stored.",
+								  GetMaxSnapshotSubxidCount(),
 								  GetMaxSnapshotSubxidCount())));
 
~~~

Verdict: [x] real bug origin  [ ] not a bug origin  [ ] can't tell
Reason: Origin wrote a count-based message without errmsg_plural, a translation defect the fix repairs.

## 11

- Origin: `2ebf25e7d70a` Perform join removal by editing the query's jointree. (2026-08-28)
- Fix: `89e06d78298e` Fix self-join elimination to avoid inheritance scans. (2026-10-14)
- File: `src/backend/optimizer/plan/analyzejoins.c`

Blamed lines as they were in the origin (line number in the fix's parent):

~~~text
1996: 			 * could potentially change the semantics of the query. Because of
~~~

The fix's change around those lines:

~~~diff
@@ -1991,13 +1991,29 @@ remove_self_joins_recurse(PlannerInfo *root, List *joinlist)
 
 			/*
-			 * We only consider ordinary relations as candidates to be
-			 * removed, and these relations should not have TABLESAMPLE
-			 * clauses specified.  Removing a relation with TABLESAMPLE clause
-			 * could potentially change the semantics of the query. Because of
-			 * UPDATE/DELETE EPQ mechanism, currently Query->resultRelation or
-			 * Query->mergeTargetRelation associated rel cannot be eliminated.
+			 * To be considered for self-join removal, the RTE must:
+			 *
+			 * 1. Be an ordinary relation.  (Someday we might support SJE on
+			 * partitioned tables, but not yet.)
+			 *
+			 * 2. Not have inh set, ie it has no inheritance children (or the
+			 * user wrote ONLY to ignore them).  Under traditional inheritance
+			 * a unique index on a parent table does not establish uniqueness
+			 * across its children.  This rule also keeps us from trying to
+			 * merge an inheritance scan with an ONLY scan, which would be
+			 * wrong.  (preprocess_relation_rtes already cleared the inh flag
+			 * for tables known not to have inheritance children.)
+			 *
+			 * 3. Not have a TABLESAMPLE clause.  Removing a relation with a
+			 * TABLESAMPLE clause would change the semantics of the query,
+			 * even if we merged it with another RTE with an identical
... (11 more lines not shown)
~~~

Verdict: [ ] real bug origin  [x] not a bug origin  [ ] can't tell
Reason: SJE inheritance bug predates the origin, which only touched the comment; fix rewrites the comment and adds an inh check.

## 12

- Origin: `0ee83dd4a994` postgres_fdw: push down FUNCTION RTE into foreign joins (2026-08-19)
- Fix: `3430fba3b0f0` postgres_fdw: Fix crash when estimating joins with functions (2026-09-10)
- File: `contrib/postgres_fdw/postgres_fdw.c`

Blamed lines as they were in the origin (line number in the fix's parent):

~~~text
6943: 	/* Server-level options, inherited from the foreign side. */
~~~

The fix's change around those lines:

~~~diff
@@ -6941,6 +6941,7 @@ init_func_stub_fpinfo(const PgFdwRelationInfo *fpinfo_foreign,
 	stub->pushdown_safe = true;
 
-	/* Server-level options, inherited from the foreign side. */
+	/* Connection information and options, inherited from the foreign side */
 	stub->server = fpinfo_foreign->server;
+	stub->user = fpinfo_foreign->user;
 	stub->shippable_extensions = fpinfo_foreign->shippable_extensions;
 	stub->fdw_startup_cost = fpinfo_foreign->fdw_startup_cost;
~~~

Verdict: [x] real bug origin  [ ] not a bug origin  [ ] can't tell
Reason: Origin added function-RTE stub fpinfo without copying user, causing the crash the fix repairs.

## 13

- Origin: `ae75d12b500f` pg_stat_statements: Add tests for SQL/JSON query patterns (2026-10-22)
- Fix: `1910daf98317` Fix handling of some SQL/JSON locations in query jumbling (2026-10-23)
- File: `contrib/pg_stat_statements/expected/sqljson.out`

Blamed lines as they were in the origin (line number in the fix's parent):

~~~text
75:      2 | SELECT JSON_VALUE(js, $1 $2 ON EMPTY ERROR ON ERROR) FROM pgss_sqljson_tab
79:      2 | SELECT JSON_VALUE(js, $1 ERROR ON EMPTY $2 ON ERROR) FROM pgss_sqljson_tab
223: -------+---------------------------------------------------------------------
224:      1 | SELECT JSON_QUERY(js, $1 $2 ARRAY ON EMPTY $3 OBJECT ON ERROR)     +
225:        |   FROM pgss_sqljson_tab
226:      2 | SELECT JSON_QUERY(js, $1 $2 ARRAY ON EMPTY) FROM pgss_sqljson_tab
227:      1 | SELECT JSON_QUERY(js, $1 $2 OBJECT ON EMPTY) FROM pgss_sqljson_tab
228:      1 | SELECT JSON_QUERY(js, $1 $2 OBJECT ON ERROR) FROM pgss_sqljson_tab
229:      1 | SELECT JSON_QUERY(js, $1 $2 ON EMPTY) FROM pgss_sqljson_tab
230:      2 | SELECT JSON_QUERY(js, $1 $2 ON ERROR) FROM pgss_sqljson_tab
433: -------+------------------------------------------------------------------
434:      1 | SELECT JSON_EXISTS(js, $1 $2 ON ERROR) FROM pgss_sqljson_tab
435:      1 | SELECT JSON_EXISTS(js, $1 $2 ON ERROR) FROM pgss_sqljson_tab
436:      2 | SELECT JSON_EXISTS(js, $1 $2 ON ERROR) FROM pgss_sqljson_tab
998:        |   JSON_TABLE(js, $1 COLUMNS (a int PATH '$.a') $2 ON ERROR) jt
~~~

The fix's change around those lines:

~~~diff
@@ -73,9 +73,9 @@ SELECT calls, query FROM pg_stat_statements ORDER BY query COLLATE "C", calls;
  calls |                                          query                                          
 -------+-----------------------------------------------------------------------------------------
-     2 | SELECT JSON_VALUE(js, $1 $2 ON EMPTY ERROR ON ERROR) FROM pgss_sqljson_tab
      1 | SELECT JSON_VALUE(js, $1 DEFAULT $2 ON EMPTY DEFAULT $3 ON ERROR) FROM pgss_sqljson_tab
      2 | SELECT JSON_VALUE(js, $1 DEFAULT $2 ON EMPTY) FROM pgss_sqljson_tab
      1 | SELECT JSON_VALUE(js, $1 DEFAULT $2 ON ERROR) FROM pgss_sqljson_tab
-     2 | SELECT JSON_VALUE(js, $1 ERROR ON EMPTY $2 ON ERROR) FROM pgss_sqljson_tab
+     2 | SELECT JSON_VALUE(js, $1 ERROR ON EMPTY NULL ON ERROR) FROM pgss_sqljson_tab
+     2 | SELECT JSON_VALUE(js, $1 NULL ON EMPTY ERROR ON ERROR) FROM pgss_sqljson_tab
      3 | SELECT JSON_VALUE(js, $1) FROM pgss_sqljson_tab
      1 | SELECT pg_stat_statements_reset() IS NOT NULL AS t
@@ -221,16 +221,16 @@ SELECT JSON_QUERY(js, '$.a' EMPTY ARRAY ON EMPTY EMPTY OBJECT ON ERROR)
 SELECT calls, query FROM pg_stat_statements ORDER BY query COLLATE "C", calls;
  calls |                                 query                                 
--------+---------------------------------------------------------------------
-     1 | SELECT JSON_QUERY(js, $1 $2 ARRAY ON EMPTY $3 OBJECT ON ERROR)     +
-       |   FROM pgss_sqljson_tab
-     2 | SELECT JSON_QUERY(js, $1 $2 ARRAY ON EMPTY) FROM pgss_sqljson_tab
-     1 | SELECT JSON_QUERY(js, $1 $2 OBJECT ON EMPTY) FROM pgss_sqljson_tab
-     1 | SELECT JSON_QUERY(js, $1 $2 OBJECT ON ERROR) FROM pgss_sqljson_tab
-     1 | SELECT JSON_QUERY(js, $1 $2 ON EMPTY) FROM pgss_sqljson_tab
-     2 | SELECT JSON_QUERY(js, $1 $2 ON ERROR) FROM pgss_sqljson_tab
+-------+-----------------------------------------------------------------------
      1 | SELECT JSON_QUERY(js, $1 DEFAULT $2 ON EMPTY) FROM pgss_sqljson_tab
... (34 more lines not shown)
~~~

Verdict: [ ] real bug origin  [x] not a bug origin  [ ] can't tell
Reason: Origin added test expected output that recorded an existing jumbling bug; the bug is in jumbling code.

## 14

- Origin: `882eb5025959` Check for Consts in function DEFAULTs and body (2026-11-09)
- Fix: `af5f25e7b063` Fix race condition adding a DEFAULT expression to a function (2026-11-09)
- File: `src/backend/commands/tablecmds.c`

Blamed lines as they were in the origin (line number in the fix's parent):

~~~text
7199: 			 * type.
~~~

The fix's change around those lines:

~~~diff
@@ -7197,6 +7197,8 @@ check_composite_type_dependency(ObjectAddress *depobj, Oid typeOid,
 			 *
 			 * Fetch the procedure definition to see which parts are using the
-			 * type.
+			 * type.  Lock it to make sure that a DEFAULT expression is not
+			 * added to it concurrently with CREATE OR REPLACE FUNCTION.
 			 */
+			LockDatabaseObject(ProcedureRelationId, objid, 0, AccessShareLock);
 			catalog_tup = SearchSysCache1(PROCOID, ObjectIdGetDatum(objid));
 			if (!HeapTupleIsValid(catalog_tup))
~~~

Verdict: [x] real bug origin  [ ] not a bug origin  [ ] can't tell
Reason: Origin added the function DEFAULT/body check without locking the function, the race the fix closes.

## 15

- Origin: `23e2a332dd24` Fix use-after-free in COPY (ON_ERROR) (2026-11-06)
- Fix: `c07545dfe1a9` Revert "Fix use-after-free in COPY (ON_ERROR)" (2026-11-06)
- File: `src/backend/commands/copyfromparse.c`

Blamed lines as they were in the origin (line number in the fix's parent):

~~~text
930: 	/* Clear the current attribute for error messages. */
933: 
~~~

The fix's change around those lines:

~~~diff
@@ -928,8 +928,4 @@ NextCopyFrom(CopyFromState cstate, ExprContext *econtext,
 	MemSet(cstate->defaults, false, num_phys_attrs * sizeof(bool));
 
-	/* Clear the current attribute for error messages. */
-	cstate->cur_attname = NULL;
-	cstate->cur_attval = NULL;
-
 	/* Get one row from source */
 	if (!cstate->routine->CopyFromOneRow(cstate, econtext, values, nulls))
~~~

Verdict: [ ] real bug origin  [x] not a bug origin  [ ] can't tell
Reason: Revert because the patch needs more work before RC2, not a repair of a bug the origin introduced.

## 16

- Origin: `69b20fdd20de` Fix infinite loop in first_value()/nth_value() with IGNORE NULLS. (2026-11-06)
- Fix: `46ed1b831fa1` Fix indentation in 69b20fdd20d. (2026-11-06)
- File: `src/backend/executor/nodeWindowAgg.c`

Blamed lines as they were in the origin (line number in the fix's parent):

~~~text
3485: 		 * than the current one as excluded, wherever it is, so we would
3486: 		 * never reach the end of the loop.
~~~

The fix's change around those lines:

~~~diff
@@ -3483,6 +3483,6 @@ ignorenulls_getfuncarginframe(WindowObject winobj, int argno,
 		 * itself: for a frame ending at UNBOUNDED FOLLOWING with EXCLUDE
 		 * GROUP or EXCLUDE TIES and no ORDER BY, it reports every row other
-		 * than the current one as excluded, wherever it is, so we would
-		 * never reach the end of the loop.
+		 * than the current one as excluded, wherever it is, so we would never
+		 * reach the end of the loop.
 		 */
 		spool_tuples(winstate, abs_pos);
~~~

Verdict: [ ] real bug origin  [x] not a bug origin  [ ] can't tell
Reason: Indentation-only fix.

## 17

- Origin: `a63df2664225` Handle PG_INT32_MIN negation overflow in right() (2026-09-01)
- Fix: `978772cf5dd6` pgindent fix for a63df2664225d06d5be (2026-09-02)
- File: `src/backend/utils/adt/varlena.c`

Blamed lines as they were in the origin (line number in the fix's parent):

~~~text
4719: 		 * Negating PG_INT32_MIN would overflow, so clamp instead.  Any n whose
4720: 		 * absolute value is at least the string's length skips the whole
4721: 		 * string, and len can't exceed PG_INT32_MAX, so this is equivalent.
~~~

The fix's change around those lines:

~~~diff
@@ -4717,7 +4717,8 @@ text_right(PG_FUNCTION_ARGS)
 	{
 		/*
-		 * Negating PG_INT32_MIN would overflow, so clamp instead.  Any n whose
-		 * absolute value is at least the string's length skips the whole
-		 * string, and len can't exceed PG_INT32_MAX, so this is equivalent.
+		 * Negating PG_INT32_MIN would overflow, so clamp instead.  Any n
+		 * whose absolute value is at least the string's length skips the
+		 * whole string, and len can't exceed PG_INT32_MAX, so this is
+		 * equivalent.
 		 */
 		if (unlikely(n == PG_INT32_MIN))
~~~

Verdict: [ ] real bug origin  [x] not a bug origin  [ ] can't tell
Reason: pgindent comment reflow only.

## 18

- Origin: `54635e6892f0` Fix CreateThread() failure checks (2026-10-15)
- Fix: `aa7b9cf132b0` Fix minor thread handle leak in pg_test_fsync on Windows (2026-10-15)
- File: `src/bin/pg_test_fsync/pg_test_fsync.c`

Blamed lines as they were in the origin (line number in the fix's parent):

~~~text
53: 	if (CreateThread(NULL, 0, process_alarm, NULL, 0, NULL) == NULL) \
~~~

The fix's change around those lines:

~~~diff
@@ -50,7 +50,11 @@ do { \
 #define START_TIMER \
 do { \
+	HANDLE		alarm_thread; \
+\
 	alarm_triggered = false; \
-	if (CreateThread(NULL, 0, process_alarm, NULL, 0, NULL) == NULL) \
+	alarm_thread = CreateThread(NULL, 0, process_alarm, NULL, 0, NULL); \
+	if (alarm_thread == NULL) \
 		pg_fatal("could not create thread for alarm"); \
+	CloseHandle(alarm_thread); \
 	gettimeofday(&start_t, NULL); \
 } while (0)
~~~

Verdict: [ ] real bug origin  [x] not a bug origin  [ ] can't tell
Reason: Thread handle leak existed before; origin only changed the failure check from INVALID_HANDLE_VALUE to NULL.

## 19

- Origin: `6168c65ddcac` Reset conflict slot's xmin when a subscription (re)starts retention. (2026-09-07)
- Fix: `b3dfd8d4ea15` Fix buildfarm failure introduced by 6168c65ddc. (2026-09-08)
- File: `src/test/subscription/t/035_conflicts.pl`

Blamed lines as they were in the origin (line number in the fix's parent):

~~~text
670: $dbb_session->query_until(
671: 	qr/starting_bg_psql/, q{
672: 	\echo starting_bg_psql
707: $dbb_session->query_until(
708: 	qr/committed/, q{
709: 	COMMIT;
710: 	\echo committed
711: });
~~~

The fix's change around those lines:

~~~diff
@@ -668,7 +668,5 @@ $node_B->safe_psql('dbb', "CREATE TABLE tab (a int PRIMARY KEY, b int)");
 # oldest active transaction ID.
 my $dbb_session = $node_B->background_psql('dbb');
-$dbb_session->query_until(
-	qr/starting_bg_psql/, q{
-	\echo starting_bg_psql
+$dbb_session->query_safe(q{
 	BEGIN;
 	SELECT txid_current();
@@ -705,9 +703,5 @@ ok( $node_B->poll_query_until(
 # Once the pinned transaction commits, the xmin must be able to advance
 # again.
-$dbb_session->query_until(
-	qr/committed/, q{
-	COMMIT;
-	\echo committed
-});
+$dbb_session->query_safe("COMMIT;");
 ok($dbb_session->quit, 'close pinned session');
 
~~~

Verdict: [x] real bug origin  [ ] not a bug origin  [ ] can't tell
Reason: Fix message says it repairs a buildfarm failure introduced by this origin's test code.

## 20

- Origin: `72ffdffd1fcc` Keep current ssl_sni setting on SSL config reload failure (2026-10-06)
- Fix: `5c74e122ef29` Fix warning message translatability (2026-10-08)
- File: `src/backend/libpq/be-secure-openssl.c`

Blamed lines as they were in the origin (line number in the fix's parent):

~~~text
602: 				errmsg("SSL configuration not reloaded, SNI remains %s", SSL_hosts->sni_enabled ? "on" : "off"),
603: 				errdetail("The SSL configuration failed to reload, previous configuration and SNI state will remain active."));
~~~

The fix's change around those lines:

~~~diff
@@ -600,6 +600,8 @@ error:
 		ereport(WARNING,
 				errcode(ERRCODE_CONFIG_FILE_ERROR),
-				errmsg("SSL configuration not reloaded, SNI remains %s", SSL_hosts->sni_enabled ? "on" : "off"),
-				errdetail("The SSL configuration failed to reload, previous configuration and SNI state will remain active."));
+				SSL_hosts->sni_enabled ?
+				errmsg("SSL configuration not reloaded, SNI remains on") :
+				errmsg("SSL configuration not reloaded, SNI remains off"),
+				errdetail("The SSL configuration failed to reload; the previous configuration and SNI state will remain active."));
 	}
 
~~~

Verdict: [x] real bug origin  [ ] not a bug origin  [ ] can't tell
Reason: Origin built the message with a %s on/off substitution, which is untranslatable; fix repairs it.

# Circadian tracer audit: huggingface__transformers

> Contains short excerpts from another open-source project under its own license. See [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).

20 traced pairs drawn at random (seed 2029, `--max-fixes 400`) from 152 traced pairs, at most one per fix commit.

A pair says: the **fix** changed lines that the **origin** commit wrote, so the origin is counted as having "later needed a fix". For each pair, look at the origin's lines and the fix's change, then tick exactly one box with `[x]`. Mark "real bug origin" only if the origin plausibly introduced the bug the fix repairs. Mark "not a bug origin" if the fix is not a bug fix, or the origin only moved, renamed or reformatted the lines. Use "can't tell" freely. Then run `python3 -m circadian audit-score <this file>`.
Run `python3 -m circadian ...` commands from inside the circadian folder (the one that contains the `circadian` package).

## 1

- Origin: `c633787a7acb` Do RoPE with mul instead of matmul (#49265) (2026-10-05)
- Fix: `dc3bd32b76d3` [`Gemma4`] Fix FA slicing (#50681) (2026-11-12)
- File: `src/transformers/models/gemma4/modular_gemma4.py`

Blamed lines as they were in the origin (line number in the fix's parent):

~~~text
50: from ...utils.generic import merge_with_config_defaults, no_inherit_decorator
~~~

The fix's change around those lines:

~~~diff
@@ -48,5 +48,5 @@ from ...utils import (
     torch_compilable_check,
 )
-from ...utils.generic import merge_with_config_defaults, no_inherit_decorator
+from ...utils.generic import is_flash_attention_requested, merge_with_config_defaults, no_inherit_decorator
 from ...utils.output_capturing import OutputRecorder, capture_outputs
 from ..auto.modeling_auto import AutoModel
~~~

Verdict: [ ] real bug origin  [x] not a bug origin  [ ] can't tell
Reason: Origin only wrote an import line; fix just adds a new name to it, unrelated to the FA slicing bug.

## 2

- Origin: `245167e06685` Fix static-cache generate() with host-side inputs and under TP (#49317) (2026-10-14)
- Fix: `b19c4a6669ea` Fix inputs dict casting in `generate` (#49731) (2026-10-19)
- File: `src/transformers/pytorch_utils.py`

Blamed lines as they were in the origin (line number in the fix's parent):

~~~text
216:         return {k: move_to_device(v, device) for k, v in value.items()}
~~~

The fix's change around those lines:

~~~diff
@@ -214,5 +214,5 @@ def move_to_device(value, device: torch.device):
         return value.to(device)
     if isinstance(value, dict):
-        return {k: move_to_device(v, device) for k, v in value.items()}
+        return type(value)({k: move_to_device(v, device) for k, v in value.items()})
     if isinstance(value, (list, tuple)):
         return type(value)(move_to_device(v, device) for v in value)
~~~

Verdict: [x] real bug origin  [ ] not a bug origin  [ ] can't tell
Reason: Origin added nested-dict device moving that returns a plain dict, losing BatchEncoding-type subclasses; fix restores the type.

## 3

- Origin: `3aeccc6d4d6b` Deprecate old input names (#49424) (2026-10-21)
- Fix: `20dc274d1bed` Fix test pil import leak (#49915) (2026-10-27)
- File: `tests/models/video_llava/test_image_processing_video_llava.py`

Blamed lines as they were in the origin (line number in the fix's parent):

~~~text
51:     @unittest.skip("Model doesn't support backends yet!")
52:     def test_pil_can_load_without_torchvision(self):
53:         pass
54: 
~~~

The fix's change around those lines:

~~~diff
@@ -49,8 +49,4 @@ class VideoLlavaImageProcessingTest(ImageProcessingTestMixin, unittest.TestCase)
         pass
 
-    @unittest.skip("Model doesn't support backends yet!")
-    def test_pil_can_load_without_torchvision(self):
-        pass
-
     def test_call_pil(self):
         for image_processing_class in self.image_processing_classes.values():
~~~

Verdict: [ ] real bug origin  [x] not a bug origin  [ ] can't tell
Reason: Origin added a test skip; fix removes it after reworking the test harness (unskip), not a bug in the origin.

## 4

- Origin: `d28b79377cdf` [`distributed`] Add expert-parallel token dispatch, default for Qwen3 MoE (#48865) (2026-10-06)
- Fix: `d88946453f94` Fix zero expert gradients in bfloat16 with expert parallelism and ep_size < fsdp_size (#49688) (2026-10-18)
- File: `src/transformers/distributed/fsdp.py`

Blamed lines as they were in the origin (line number in the fix's parent):

~~~text
221:                 if torch.distributed.get_backend(expert_mesh.get_group()) != "nccl":
222:                     # Non-NCCL backends need to sum first, then apply the division otherwise it runtime error.
~~~

The fix's change around those lines:

~~~diff
@@ -219,6 +219,6 @@ def apply_fully_sharded_data_parallelism(model: nn.Module, mesh_manager: MeshMan
                 # not efsdp_size batches (the relationship is efsdp_size = fsdp_size * tp_size / ep_size)
                 module.set_gradient_divide_factor(float(distributed_config.fsdp_size))
-                if torch.distributed.get_backend(expert_mesh.get_group()) != "nccl":
-                    # Non-NCCL backends need to sum first, then apply the division otherwise it runtime error.
+                # FSDP2 applies a divide factor other than the group size through PREMUL_SUM, which non-NCCL backends
+                # reject and NCCL zeroes in bfloat16 up to torch 2.13 (pytorch/pytorch#190747): sum, divide locally.
                 module.set_force_sum_reduction_for_comms(True)
 
~~~

Verdict: [x] real bug origin  [ ] not a bug origin  [ ] can't tell
Reason: Origin limited force-sum reduction to non-NCCL backends, so NCCL bf16 with a non-group divide factor zeroed expert grads.

## 5

- Origin: `865e28f9d6fd` 🚨 Safe-ize pi0 graphs (#50160) (2026-11-03)
- Fix: `664369a4fb16` fix multi GPU tests for pi05 (#51226) (2026-11-26)
- File: `src/transformers/models/pi0/modular_pi0.py`

Blamed lines as they were in the origin (line number in the fix's parent):

~~~text
445:         return torch.where(special_image_mask[..., None], image_embeds, inputs_embeds)
~~~

The fix's change around those lines:

~~~diff
@@ -443,5 +443,5 @@ class PI0Model(PI0PreTrainedModel):
         inputs_embeds = self.vlm.get_input_embeddings()(input_ids.masked_fill(special_image_mask, 0))
         image_embeds = image_embeds.to(inputs_embeds.device, inputs_embeds.dtype)
-        return torch.where(special_image_mask[..., None], image_embeds, inputs_embeds)
+        return torch.where(special_image_mask[..., None].to(inputs_embeds.device), image_embeds, inputs_embeds)
 
     @can_return_tuple
~~~

Verdict: [x] real bug origin  [ ] not a bug origin  [ ] can't tell
Reason: Origin's new torch.where used the mask without moving it to inputs_embeds' device, breaking multi-GPU.

## 6

- Origin: `049833fdcbc1` [CI] no split modules for SAM (#49766) (2026-10-20)
- Fix: `f9494d9b3326` Fix multi-GPU splits inside blocks for 9 vision models (#51376) (2026-11-30)
- File: `src/transformers/models/sam_hq/modeling_sam_hq.py`

Blamed lines as they were in the origin (line number in the fix's parent):

~~~text
442:     _no_split_modules = ["SamHQVisionLayer"]
~~~

The fix's change around those lines:

~~~diff
@@ -440,5 +440,5 @@ class SamHQPreTrainedModel(PreTrainedModel):
     main_input_name = "pixel_values"
     input_modalities = ("image",)
-    _no_split_modules = ["SamHQVisionLayer"]
+    _no_split_modules = ["SamHQVisionLayer", "SamHQTwoWayAttentionBlock"]
     supports_gradient_checkpointing = True
     _supports_sdpa = True
~~~

Verdict: [ ] real bug origin  [x] not a bug origin  [ ] can't tell
Reason: Origin only swapped VisionAttention for VisionLayer; the missing TwoWayAttentionBlock gap predates it.

## 7

- Origin: `f1eff6352f15` Fix flaky `Owlv2ModelTest::test_eager_matches_sdpa_inference_01_fp16_pad_left` (#50403) (2026-11-05)
- Fix: `6b3d795144f3` [CI] Fix tests after default kernels (#47773) - part 2: flash attention equivalence / padding-free tests (#51442) (2026-11-30)
- File: `tests/models/owlvit/test_modeling_owlvit.py`

Blamed lines as they were in the origin (line number in the fix's parent):

~~~text
234:         # the last position, so the pooled token never lands on the left-padded positions used in
235:         # `test_eager_matches_sdpa_inference`: such a token attends to nothing (causal mask) and eager/SDPA diverge.
237:         input_ids[:, -1] = self.vocab_size - 1
~~~

The fix's change around those lines:

~~~diff
@@ -232,8 +232,10 @@ class OwlViTTextModelTester(ModelTesterConfigMixin):
     def prepare_config_and_inputs(self):
         # The text model pools at `input_ids.argmax(-1)` (the EOS token has the highest id). Put a unique highest id at
-        # the last position, so the pooled token never lands on the left-padded positions used in
-        # `test_eager_matches_sdpa_inference`: such a token attends to nothing (causal mask) and eager/SDPA diverge.
+        # the second to last position, so the pooled token is neither on the left-padded positions used in
+        # `test_eager_matches_sdpa_inference` (such a token attends to nothing with the causal mask) nor on the masked
+        # last position of `test_flash_attn_2_inference_equivalence_right_padding`: the outputs at masked positions are
+        # not defined, so eager/SDPA/flash attention diverge there.
         input_ids = ids_tensor([self.batch_size * self.num_queries, self.seq_length], self.vocab_size - 1)
-        input_ids[:, -1] = self.vocab_size - 1
+        input_ids[:, -2] = self.vocab_size - 1
         input_mask = None
 
~~~

Verdict: [ ] real bug origin  [x] not a bug origin  [ ] can't tell
Reason: Origin's test setup was fine; it broke later when default kernels added flash right-padding tests.

## 8

- Origin: `4b7a509a946e` Improve Mistral Large 4 cache sharing (#50305) (2026-11-03)
- Fix: `cdb75de4adf7` Fix Mistral Large 4 config (#50418) (2026-11-05)
- File: `utils/check_config_attributes.py`

Blamed lines as they were in the origin (line number in the fix's parent):

~~~text
237:     "MistralLarge4TextConfig": ["layer_types", "first_k_dense_replace", "no_rope_layer_interval", "kv_source_layers"],
~~~

The fix's change around those lines:

~~~diff
@@ -235,5 +235,5 @@ SPECIAL_CASES_TO_ALLOW = {
     "DeepseekV32Config": ["head_dim", "layer_types", "mlp_bias", "first_k_dense_replace", "n_routed_experts"],
     "GlmMoeDsaConfig": ["head_dim", "layer_types", "mlp_bias", "first_k_dense_replace", "n_routed_experts"],
-    "MistralLarge4TextConfig": ["layer_types", "first_k_dense_replace", "no_rope_layer_interval", "kv_source_layers"],
+    "MistralLarge4TextConfig": ["layer_types", "first_k_dense_replace", "kv_source_layers"],
     "EsmFoldConfig": ["esm_ablate_pairwise", "esm_ablate_sequence", "esm_input_dropout", "esm_type"],
     "TrunkConfig": ["cpu_grad_checkpoint", "layer_drop"],
~~~

Verdict: [ ] real bug origin  [x] not a bug origin  [ ] can't tell
Reason: Origin only added kv_source_layers; the fix removes no_rope_layer_interval, which predates the origin.

## 9

- Origin: `86fdf1595ab8` Drop None-valued keys from messages in `apply_chat_template` (#45422) (2026-11-09)
- Fix: `32607642d06a` Fix apply_chat_template with message objects (#50818) (2026-11-20)
- File: `src/transformers/processing_utils.py`

Blamed lines as they were in the origin (line number in the fix's parent):

~~~text
2257:         # Normalize: drop the keys whose value is None.
2258:         # Some APIs (e.g. OpenAI) return `content=None` or `tool_calls=None`, but many chat templates crash or
2259:         # produce wrong output (e.g. rendering literal "None") on them, while they handle a missing key.
2260:         conversations = [
2261:             [{k: v for k, v in msg.items() if v is not None} for msg in conversation] for conversation in conversations
2262:         ]
~~~

The fix's change around those lines:

~~~diff
@@ -2255,10 +2256,6 @@ class ProcessorMixin(PushToHubMixin):
             conversations = [conversation]
 
-        # Normalize: drop the keys whose value is None.
-        # Some APIs (e.g. OpenAI) return `content=None` or `tool_calls=None`, but many chat templates crash or
-        # produce wrong output (e.g. rendering literal "None") on them, while they handle a missing key.
-        conversations = [
-            [{k: v for k, v in msg.items() if v is not None} for msg in conversation] for conversation in conversations
-        ]
+        # Normalize: convert message objects to dicts and drop the keys whose value is None
+        conversations = [_normalize_chat_messages(conversation) for conversation in conversations]
 
         # Normalize OpenAI-style "image_url" content blocks to HuggingFace-style "image" blocks
~~~

Verdict: [x] real bug origin  [ ] not a bug origin  [ ] can't tell
Reason: Origin's msg.items() normalization crashes on dataclass/pydantic message objects; fix converts them first.

## 10

- Origin: `03238b259958` Fold GQA query heads onto their KV head when decoding instead of repeating K/V (#49743) (2026-11-04)
- Fix: `2aab563bd5c9` [`SDPA`] Fix decode under compile (#50388) (2026-11-05)
- File: `src/transformers/integrations/sdpa_attention.py`

Blamed lines as they were in the origin (line number in the fix's parent):

~~~text
132:         elif q_length == 1:
~~~

The fix's change around those lines:

~~~diff
@@ -130,5 +130,5 @@ def sdpa_attention_forward(
         if use_gqa_in_sdpa(attention_mask, key, value):
             sdpa_kwargs["enable_gqa"] = True
-        elif q_length == 1:
+        elif q_length == 1 and not is_torchdynamo_compiling():
             query = pack_gqa(query, module.num_key_value_groups)
             attention_mask = pack_gqa(attention_mask, module.num_key_value_groups)
~~~

Verdict: [x] real bug origin  [ ] not a bug origin  [ ] can't tell
Reason: Origin's pack_gqa decode path breaks under torch.compile; fix gates it off when compiling.

## 11

- Origin: `a8f6bda51d95` fix(tests_fetcher): use posix paths throughout, eliminate all os.path.sep/os.path.join patterns (#50219) (2026-11-02)
- Fix: `3568df44fff5` fix(fetcher): case-sensitive submodule check on case-insensitive filesystems (Windows) (#50326) (2026-11-03)
- File: `utils/tests_fetcher.py`

Blamed lines as they were in the origin (line number in the fix's parent):

~~~text
766:                             f"{module.replace('__init__.py', '')}{i}.py"
~~~

The fix's change around those lines:

~~~diff
@@ -760,14 +777,18 @@ def get_module_dependencies(module_fname: str, cache: dict[str, list[str]] | Non
 
                 if len(imports) > 0:
-                    # If there are any objects lefts, they may be a submodule
+                    # If there are any objects lefts, they may be a submodule.
+                    # Read the directory listing once; set-membership checks are O(1) and
+                    # exact-case, so a single listdir() replaces two _file_exists_case_sensitive
+                    # calls per import (which each called listdir internally).
                     path_to_module = PATH_TO_REPO / module.replace("__init__.py", "")
+                    try:
+                        disk_files = set(os.listdir(path_to_module))
+                    except OSError:
+                        disk_files = set()
+                    submodule_names = {i for i in imports if f"{i}.py" in disk_files}
                     dependencies.extend(
-                        [
-                            f"{module.replace('__init__.py', '')}{i}.py"
-                            for i in imports
-                            if (path_to_module / f"{i}.py").is_file()
-                        ]
+                        f"{module.replace('__init__.py', '')}{i}.py" for i in imports if i in submodule_names
                     )
-                    imports = [i for i in imports if not (path_to_module / f"{i}.py").is_file()]
+                    imports = [i for i in imports if i not in submodule_names]
                     if len(imports) > 0:
... (1 more lines not shown)
~~~

Verdict: [ ] real bug origin  [x] not a bug origin  [ ] can't tell
Reason: Origin only replaced os.path.join with an f-string; the case-insensitive is_file() check predates it.

## 12

- Origin: `763a150e59e2` 🚨 [ROCm] gpt-oss: route FA3 to aiter-flash-attn, generate ROCm fixtures (#46837) (2026-09-24)
- Fix: `f61791ca0c02` [`GptOss`] Fix the kernels autodispatch test (#50630) (2026-11-12)
- File: `tests/models/gpt_oss/test_modeling_gpt_oss.py`

Blamed lines as they were in the origin (line number in the fix's parent):

~~~text
135:         # `kernels>=0.15` requires an explicit version/revision pin on `get_kernel(...)`.
~~~

The fix's change around those lines:

~~~diff
@@ -133,6 +133,12 @@ class GptOssModelTest(CausalLMModelTest, unittest.TestCase):
         config, inputs_dict = self.model_tester.prepare_config_and_inputs_for_common()
         expected_kernel = _FA3_KERNEL
-        # `kernels>=0.15` requires an explicit version/revision pin on `get_kernel(...)`.
+
+        try:
             flash = get_kernel(expected_kernel, version=get_attn_kernel_version(expected_kernel))
+        except RuntimeError as e:
+            if "does not support the current device" in str(e):
+                self.skipTest("FA3 kernel is not supported on this device")
+            raise
+
         if flash is None:
             self.skipTest(f"{expected_kernel} is not available, skipping auto-correction test.")
~~~

Verdict: [ ] real bug origin  [x] not a bug origin  [ ] can't tell
Reason: Origin line is a comment; fix adds a skip for unsupported devices.

## 13

- Origin: `d28b79377cdf` [`distributed`] Add expert-parallel token dispatch, default for Qwen3 MoE (#48865) (2026-10-06)
- Fix: `eb943c26b926` Fix DeepGEMM Mega MoE under expert parallelism (#49428) (2026-10-16)
- File: `src/transformers/distributed/mixin.py`

Blamed lines as they were in the origin (line number in the fix's parent):

~~~text
226:             if {"ep_router", "moe_tp_experts"}.issubset(ep_plan.values()):
~~~

The fix's change around those lines:

~~~diff
@@ -224,6 +224,7 @@ class DistributedMixin:
             ep_mesh = mesh_manager.get_mesh("ep")
 
-            if {"ep_router", "moe_tp_experts"}.issubset(ep_plan.values()):
-                # Legacy masked EP: the EP group is the TP group, every rank keeps every token.
+            if "megamoe_experts" in ep_plan.values() or {"ep_router", "moe_tp_experts"}.issubset(ep_plan.values()):
+                # Legacy masked EP, or Mega MoE dispatching inside its kernel: the EP group is the TP group, every
+                # rank keeps every token.
                 model = apply_tensor_parallelism(model, tp_mesh, ep_plan)
             elif "ep_dispatch_experts" in ep_plan.values():
~~~

Verdict: [x] real bug origin  [ ] not a bug origin  [ ] can't tell
Reason: Origin's new EP branching dropped the existing megamoe_experts plan from the TP path, a regression the fix restores.

## 14

- Origin: `9bda615d7b67` 🚨 Attention 🚨 Deprecate "paged|" prefix for SDPA and flash  (#49112) (2026-10-01)
- Fix: `9b322e72291d` Fix torch_float casting to int instead of float (#47468) (2026-10-22)
- File: `tests/utils/test_generic.py`

Blamed lines as they were in the origin (line number in the fix's parent):

~~~text
37: from transformers.utils.generic import retry
~~~

The fix's change around those lines:

~~~diff
@@ -35,5 +35,5 @@ from transformers.utils import (
     transpose,
 )
-from transformers.utils.generic import retry
+from transformers.utils.generic import retry, torch_float
 
 
~~~

Verdict: [ ] real bug origin  [x] not a bug origin  [ ] can't tell
Reason: Origin only wrote an import line; fix extends it to import torch_float for a new test.

## 15

- Origin: `d4f69a869d66` :rotating_light: SubConfigSpec for centralized init of subconfigs  (#48282) (2026-10-08)
- Fix: `9c59c0c67339` fix: treat every declared field of the config class as a default fixes #49456 (#49466) (2026-10-09)
- File: `src/transformers/configuration_utils.py`

Blamed lines as they were in the origin (line number in the fix's parent):

~~~text
1488:         default_config = self.default_config_fields()
~~~

The fix's change around those lines:

~~~diff
@@ -1486,9 +1486,10 @@ class PreTrainedConfig(PushToHubMixin, RotaryEmbeddingConfigMixin, Heterogeneous
         """
         generation_params = {}
-        default_config = self.default_config_fields()
+        # Declared model config fields are valid even when their default is None (e.g. Whisper's suppress_tokens).
+        config_fields = {field.name for field in fields(self)}
         for key in GenerationConfig._get_default_generation_params().keys():
             if key == "use_cache":
                 continue  # common key for most models
-            if hasattr(self, key) and getattr(self, key) is not None and key not in default_config:
+            if hasattr(self, key) and getattr(self, key) is not None and key not in config_fields:
                 generation_params[key] = getattr(self, key)
 
~~~

Verdict: [x] real bug origin  [ ] not a bug origin  [ ] can't tell
Reason: Origin switched to default_config_fields(), so declared fields with None default (Whisper suppress_tokens) were misread; issue #49456 a day later.

## 16

- Origin: `21848ed2d353` Fix tests_fetcher backbone step (never worked since introduction) (#49742) (2026-10-20)
- Fix: `e03c353939b8` fix(tests_fetcher): handle `X as X` re-export syntax and duplicate module entries (#50253) (2026-11-02)
- File: `tests/repo_utils/test_tests_fetcher.py`

Blamed lines as they were in the origin (line number in the fix's parent):

~~~text
694:         assert expected_tests_for_qwen2.isdisjoint(set(reverse_map[f"{models_dir}/qwen2/tokenization_qwen2.py"]))
~~~

The fix's change around those lines:

~~~diff
@@ -692,5 +742,15 @@ src/transformers/configuration_utils.py
         }
         assert expected_tests_for_qwen2.issubset(set(reverse_map[f"{models_dir}/qwen2/modeling_qwen2.py"]))
-        assert expected_tests_for_qwen2.isdisjoint(set(reverse_map[f"{models_dir}/qwen2/tokenization_qwen2.py"]))
+        # PR #50253 fixed the "X as Y" import bug in extract_imports (imports like
+        # `from .tokenization_qwen2 import PRETOKENIZE_REGEX as _QWEN2_SPLIT` were silently
+        # dropped before the fix). After the fix, tokenization_qwen2.py is now correctly traced
+        # as a dep of qwen2_audio/got_ocr2 tests through the following chain:
+        #   tokenization_qwen2.py → gguf_tokenizer_mapping.py (PRETOKENIZE_REGEX as _QWEN2_SPLIT)
+        #     → modeling_gguf_pytorch_utils.py ← configuration_utils.py (lazy import)
+        #     ← all model configs ← all model tests (~1140 tests)
+        # This large blast radius is undesired, but reducing it (e.g. restructuring the lazy
+        # GGUF imports) is out of scope here and should be addressed in a separate PR as part
+        # of a series of progressive fixes.
+        # assert expected_tests_for_qwen2.isdisjoint(set(reverse_map[f"{models_dir}/qwen2/tokenization_qwen2.py"]))
 
     def test_preprocessor_files_trigger_their_tests_and_test_processing(self):
~~~

Verdict: [ ] real bug origin  [x] not a bug origin  [ ] can't tell
Reason: Test assertion was correct when written; the fix comments it out because another fix changed import tracing.

## 17

- Origin: `d70b233f4535` [Model] Add native Ling 3.0 Flash support (#49446) (2026-10-14)
- Fix: `323aa47fcb55` Fix per-layer SwiGLU clipping in BailingHybrid (#50574) (2026-11-30)
- File: `src/transformers/models/bailing_hybrid/modular_bailing_hybrid.py`

Blamed lines as they were in the origin (line number in the fix's parent):

~~~text
33:     DeepseekV3Experts,
35:     DeepseekV3MLP,
202: class BailingHybridExperts(DeepseekV3Experts):
206: class BailingHybridMLP(DeepseekV3MLP):
207:     pass
430:     pass
434:     pass
~~~

The fix's change around those lines:

~~~diff
@@ -31,7 +31,5 @@ from ...models.deepseek_v3.configuration_deepseek_v3 import DeepseekV3Config
 from ...models.deepseek_v3.modeling_deepseek_v3 import (
     DeepseekV3Attention,
-    DeepseekV3Experts,
     DeepseekV3ForCausalLM,
-    DeepseekV3MLP,
     DeepseekV3MoE,
     DeepseekV3RotaryEmbedding,
@@ -200,10 +219,17 @@ class BailingHybridRotaryEmbedding(DeepseekV3RotaryEmbedding):
 
 
-class BailingHybridExperts(DeepseekV3Experts):
+class BailingHybridExperts(Step3p7Experts):
     pass
 
 
-class BailingHybridMLP(DeepseekV3MLP):
-    pass
+class BailingHybridMLP(Step3p7MLP):
+    """Ling's shared experts use the same post-activation clipping as Step3p7."""
+
+    def __init__(self, config, intermediate_size=None, layer_idx=None):
+        super().__init__(config, layer_idx)
+        self.intermediate_size = config.intermediate_size if intermediate_size is None else intermediate_size
+        self.gate_proj = nn.Linear(self.hidden_size, self.intermediate_size, bias=False)
... (27 more lines not shown)
~~~

Verdict: [x] real bug origin  [ ] not a bug origin  [ ] can't tell
Reason: Origin added Ling on DeepseekV3 MLP/experts without the model's SwiGLU clipping; fix adds it.

## 18

- Origin: `ea9259355388` Fix: use torch.accelerator device APIs so TP loading works again on TPU (#49502) (2026-10-12)
- Fix: `1d8544b25c67` [tests] Fix SpeechT5 coverage and TPU device selection (#51171) (2026-11-25)
- File: `src/transformers/testing_utils.py`

Blamed lines as they were in the origin (line number in the fix's parent):

~~~text
3467:     BACKEND_DEVICE_COUNT["tpu"] = torch.accelerator.device_count
~~~

The fix's change around those lines:

~~~diff
@@ -3462,8 +3462,16 @@ if is_torch_xpu_available():
 
 if is_torch_available() and is_torch_tpu_available():
+
+    def _tpu_device_count() -> int:
+        # Before the first TPU op, device_count() ignores TPU_VISIBLE_DEVICES.
+        # Apply it here so test collection doesn't claim TPU chips.
+        count = torch.accelerator.device_count()
+        visible = os.environ.get("TPU_VISIBLE_DEVICES")
+        return min(count, len(visible.split(","))) if visible else count
+
     # `torch.tpu` does not expose the whole accelerator API yet, so anything missing is left out and
     # falls back to the `default` entry of its table rather than being faked here.
     BACKEND_MANUAL_SEED["tpu"] = torch.tpu.manual_seed
-    BACKEND_DEVICE_COUNT["tpu"] = torch.accelerator.device_count
+    BACKEND_DEVICE_COUNT["tpu"] = _tpu_device_count
     BACKEND_SYNCHRONIZE["tpu"] = torch.accelerator.synchronize
     BACKEND_TORCH_ACCELERATOR_MODULE["tpu"] = torch.tpu
~~~

Verdict: [ ] real bug origin  [x] not a bug origin  [ ] can't tell
Reason: Origin swapped torch.tpu.device_count for torch.accelerator.device_count; ignoring TPU_VISIBLE_DEVICES likely predates it.

## 19

- Origin: `eb943c26b926` Fix DeepGEMM Mega MoE under expert parallelism (#49428) (2026-10-16)
- Fix: `e4e4e98845fc` fix some error in quantization xpu ci test (#49910) (2026-11-11)
- File: `tests/quantization/finegrained_fp8/test_fp8.py`

Blamed lines as they were in the origin (line number in the fix's parent):

~~~text
89:         config = FineGrainedFP8HfQuantizer(FineGrainedFP8Config()).update_tp_plan(config)
90:         self.assertEqual(config.base_model_ep_plan["layers.*.mlp.experts"], "megamoe_experts")
92:             DistributedConfig(tp_size=1, fsdp_size=8, ep_size=8)._validate_resolved_ep_plan(config.base_model_ep_plan)
~~~

The fix's change around those lines:

~~~diff
@@ -87,8 +87,11 @@ class FineGrainedFP8ConfigTest(unittest.TestCase):
         config = DeepseekV4Config()
         config._experts_implementation = "deepgemm_megamoe"
-        config = FineGrainedFP8HfQuantizer(FineGrainedFP8Config()).update_tp_plan(config)
-        self.assertEqual(config.base_model_ep_plan["layers.*.mlp.experts"], "megamoe_experts")
+        model = Mock(config=config)
+        model.named_parameters.return_value = []
+        ep_plan = config.base_model_ep_plan.copy()
+        FineGrainedFP8HfQuantizer(FineGrainedFP8Config()).update_parallel_plan(model, ep_plan)
+        self.assertEqual(ep_plan["layers.*.mlp.experts"], "megamoe_experts")
         with self.assertRaisesRegex(ValueError, "Mega MoE expert parallelism requires `ep_size=tp_size`"):
-            DistributedConfig(tp_size=1, fsdp_size=8, ep_size=8)._validate_resolved_ep_plan(config.base_model_ep_plan)
+            DistributedConfig(tp_size=1, fsdp_size=8, ep_size=8)._validate_resolved_ep_plan(ep_plan)
 
 
~~~

Verdict: [ ] real bug origin  [x] not a bug origin  [ ] can't tell
Reason: Test refactor for an API rename (update_tp_plan to update_parallel_plan), not a bug fix.

## 20

- Origin: `14d763705171` Remove examples (#49357) (2026-10-13)
- Fix: `a8f6bda51d95` fix(tests_fetcher): use posix paths throughout, eliminate all os.path.sep/os.path.join patterns (#50219) (2026-11-02)
- File: `utils/tests_fetcher.py`

Blamed lines as they were in the origin (line number in the fix's parent):

~~~text
1084:         test_files_to_run = glob.glob("tests/**/test_**.py", recursive=True)
~~~

The fix's change around those lines:

~~~diff
@@ -1082,5 +1083,5 @@ def infer_tests_to_run(output_file: str, diff_with_last_commit: bool = False, te
         or commit_flags["test_all"]
     ):
-        test_files_to_run = glob.glob("tests/**/test_**.py", recursive=True)
+        test_files_to_run = [Path(f).as_posix() for f in glob.glob("tests/**/test_**.py", recursive=True)]
         if len(model_impacted) >= NUM_MODELS_TO_TRIGGER_FULL_CI:
             print(
~~~

Verdict: [ ] real bug origin  [x] not a bug origin  [ ] can't tell
Reason: Origin only removed the examples glob; Windows path separators were an existing issue.

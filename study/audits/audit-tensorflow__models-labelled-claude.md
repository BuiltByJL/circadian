# Circadian tracer audit: tensorflow__models

> Contains short excerpts from another open-source project under its own license. See [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).

20 traced pairs drawn at random (seed 2029, `--max-fixes 400`) from 640 traced pairs, at most one per fix commit.

A pair says: the **fix** changed lines that the **origin** commit wrote, so the origin is counted as having "later needed a fix". For each pair, look at the origin's lines and the fix's change, then tick exactly one box with `[x]`. Mark "real bug origin" only if the origin plausibly introduced the bug the fix repairs. Mark "not a bug origin" if the fix is not a bug fix, or the origin only moved, renamed or reformatted the lines. Use "can't tell" freely. Then run `python3 -m circadian audit-score <this file>`.
Run `python3 -m circadian ...` commands from inside the circadian folder (the one that contains the `circadian` package).

## 1

- Origin: `1a33c6429b41` seq2seq model (2020-08-08)
- Fix: `54832af86a4f` Fix Transformer inference savedmodel. Keras model serialization causes a lot of problems. (2020-08-24)
- File: `official/nlp/modeling/models/seq2seq_transformer.py`

Blamed lines as they were in the origin (line number in the fix's parent):

~~~text
248:         batch_size = encoder_outputs.shape.as_list()[0]
251:         batch_size = tf.shape(encoder_outputs)[0]
256: 
~~~

The fix's change around those lines:

~~~diff
@@ -246,15 +246,13 @@ class Seq2SeqTransformer(tf.keras.Model):
       encoder_outputs = tf.cast(encoder_outputs, self._dtype)
       if self._padded_decode:
-        batch_size = encoder_outputs.shape.as_list()[0]
         max_decode_length = self._decode_max_length
       else:
-        batch_size = tf.shape(encoder_outputs)[0]
         max_decode_length = self._decode_max_length or (
             tf.shape(encoder_outputs)[1] + self._extra_decode_length)
       encoder_decoder_attention_bias = tf.cast(encoder_decoder_attention_bias,
                                                self._dtype)
-
       symbols_to_logits_fn = self._get_symbols_to_logits_fn(max_decode_length)
 
+      batch_size = tf.shape(encoder_outputs)[0]
       # Create initial set of IDs that will be passed to symbols_to_logits_fn.
       initial_ids = tf.zeros([batch_size], dtype=tf.int32)
~~~

Verdict: [x] real bug origin  [ ] not a bug origin  [ ] can't tell
Reason: Origin wrote the static-shape batch_size for padded decode, which the fix replaces with tf.shape because it broke SavedModel export.

## 2

- Origin: `420a7253e034` Refactor tests for Object Detection API. (#8688) (2020-06-17)
- Fix: `aa773be8f5af` Fix notebook URL (2020-07-29)
- File: `research/object_detection/colab_tutorials/object_detection_tutorial.ipynb`

Blamed lines as they were in the origin (line number in the fix's parent):

~~~text
13:         "  \u003ca target=\"_blank\"  href=\"https://colab.sandbox.google.com/github/tensorflow/models/blob/master/research/object_detection/colab_tutorials/colab_tutorials/object_detection_tutorial.ipynb\"\u003e\n",
17:         "  \u003ca target=\"_blank\"  href=\"https://github.com/tensorflow/models/blob/master/research/object_detection/colab_tutorials/colab_tutorials/object_detection_tutorial.ipynb\"\u003e\n",
~~~

The fix's change around those lines:

~~~diff
@@ -11,9 +11,9 @@
         "\n",
         "\u003ctable align=\"left\"\u003e\u003ctd\u003e\n",
-        "  \u003ca target=\"_blank\"  href=\"https://colab.sandbox.google.com/github/tensorflow/models/blob/master/research/object_detection/colab_tutorials/colab_tutorials/object_detection_tutorial.ipynb\"\u003e\n",
+        "  \u003ca target=\"_blank\"  href=\"https://colab.sandbox.google.com/github/tensorflow/models/blob/master/research/object_detection/colab_tutorials/object_detection_tutorial.ipynb\"\u003e\n",
         "    \u003cimg src=\"https://www.tensorflow.org/images/colab_logo_32px.png\" /\u003eRun in Google Colab\n",
         "  \u003c/a\u003e\n",
         "\u003c/td\u003e\u003ctd\u003e\n",
-        "  \u003ca target=\"_blank\"  href=\"https://github.com/tensorflow/models/blob/master/research/object_detection/colab_tutorials/colab_tutorials/object_detection_tutorial.ipynb\"\u003e\n",
+        "  \u003ca target=\"_blank\"  href=\"https://github.com/tensorflow/models/blob/master/research/object_detection/colab_tutorials/object_detection_tutorial.ipynb\"\u003e\n",
         "    \u003cimg width=32px src=\"https://www.tensorflow.org/images/GitHub-Mark-32px.png\" /\u003eView source on GitHub\u003c/a\u003e\n",
         "\u003c/td\u003e\u003c/table\u003e"
~~~

Verdict: [x] real bug origin  [ ] not a bug origin  [ ] can't tell
Reason: Origin wrote the notebook links with a doubled colab_tutorials/ path; the fix corrects the broken URLs.

## 3

- Origin: `a7b55e817eb1` enable `AutoAugment` augmentation (2022-03-29)
- Fix: `170eb70b77cf` fix runtime dtype (2022-03-29)
- File: `official/vision/beta/projects/panoptic_maskrcnn/configs/panoptic_deeplab.py`

Blamed lines as they were in the origin (line number in the fix's parent):

~~~text
184:           mixed_precision_dtype='float32', enable_xla=True),
~~~

The fix's change around those lines:

~~~diff
@@ -182,5 +182,5 @@ def panoptic_deeplab_coco() -> cfg.ExperimentConfig:
   config = cfg.ExperimentConfig(
       runtime=cfg.RuntimeConfig(
-          mixed_precision_dtype='float32', enable_xla=True),
+          mixed_precision_dtype='bfloat16', enable_xla=True),
       task=PanopticDeeplabTask(
           init_checkpoint='gs://cloud-tpu-checkpoints/vision-2.0/deeplab/deeplab_resnet50_imagenet/ckpt-62400',  # pylint: disable=line-too-long
~~~

Verdict: [ ] real bug origin  [x] not a bug origin  [ ] can't tell
Reason: Config tuning (float32 to bfloat16 for speed), not a bug fix.

## 4

- Origin: `59aa67328d1d` Unfreeze keras version as incorrect version issue was fixed. This also resolved the endless TF ODT API pip install issue. (2021-12-02)
- Fix: `5212bb9f5571` Fix pyparsing to avoid API related error. (2022-05-24)
- File: `research/object_detection/packages/tf2/setup.py`

Blamed lines as they were in the origin (line number in the fix's parent):

~~~text
23:     'keras'
~~~

The fix's change around those lines:

~~~diff
@@ -21,5 +21,6 @@ REQUIRED_PACKAGES = [
     'tf-models-official>=2.5.1',
     'tensorflow_io',
-    'keras'
+    'keras',
+    'pyparsing==2.4.7'  # TODO(b/204103388)
 ]
 
~~~

Verdict: [ ] real bug origin  [x] not a bug origin  [ ] can't tell
Reason: Fix pins pyparsing after a later upstream API change; the origin's 'keras' line was fine and was only touched to add a comma.

## 5

- Origin: `9691ef7a2a64` Add compat.v1 to support TF 2.0 in mnist (2019-10-16)
- Fix: `97f97d996672` Fix indent (2019-10-17)
- File: `official/mnist/mnist.py`

Blamed lines as they were in the origin (line number in the fix's parent):

~~~text
147:         train_op=optimizer.minimize(loss,
~~~

The fix's change around those lines:

~~~diff
@@ -145,5 +145,6 @@ def model_fn(features, labels, mode, params):
         mode=tf.estimator.ModeKeys.TRAIN,
         loss=loss,
-        train_op=optimizer.minimize(loss,
+        train_op=optimizer.minimize(
+            loss,
             tf.compat.v1.train.get_or_create_global_step()))
   if mode == tf.estimator.ModeKeys.EVAL:
~~~

Verdict: [ ] real bug origin  [x] not a bug origin  [ ] can't tell
Reason: Pure indentation/style change; no behaviour fixed.

## 6

- Origin: `413d3f7e0a93` [nlp][translation] Move code needed to compute bleu to metrics. Also cleaned up py2 dependency. (2021-01-14)
- Fix: `03a5f09a095c` Fix BLEU computation when ratio=0.0 (2021-07-28)
- File: `official/nlp/metrics/bleu.py`

Blamed lines as they were in the origin (line number in the fix's parent):

~~~text
92:     max_order: maximum length in tokens of the n-grams returned by this
93:         methods.
107: def compute_bleu(reference_corpus, translation_corpus, max_order=4,
112:     reference_corpus: list of references for each translation. Each
113:         reference should be tokenized into a list of tokens.
114:     translation_corpus: list of translations to score. Each translation
137:     overlap = dict((ngram,
138:                     min(count, translation_ngram_counts[ngram]))
144:       possible_matches_by_order[len(ngram) - 1] += translation_ngram_counts[
145:           ngram]
154:         precisions[i] = float(matches_by_order[i]) / possible_matches_by_order[
155:             i]
168:     bp = math.exp(1 - 1. / ratio) if ratio < 1.0 else 1.0
~~~

The fix's change around those lines:

~~~diff
@@ -90,6 +90,5 @@ def _get_ngrams_with_counter(segment, max_order):
   Args:
     segment: text segment from which n-grams will be extracted.
-    max_order: maximum length in tokens of the n-grams returned by this
-        methods.
+    max_order: maximum length in tokens of the n-grams returned by this methods.
 
   Returns:
@@ -105,13 +104,15 @@ def _get_ngrams_with_counter(segment, max_order):
 
 
-def compute_bleu(reference_corpus, translation_corpus, max_order=4,
+def compute_bleu(reference_corpus,
+                 translation_corpus,
+                 max_order=4,
                  use_bp=True):
   """Computes BLEU score of translated segments against one or more references.
 
   Args:
-    reference_corpus: list of references for each translation. Each
-        reference should be tokenized into a list of tokens.
-    translation_corpus: list of translations to score. Each translation
+    reference_corpus: list of references for each translation. Each reference
       should be tokenized into a list of tokens.
+    translation_corpus: list of translations to score. Each translation should
... (37 more lines not shown)
~~~

Verdict: [ ] real bug origin  [x] not a bug origin  [ ] can't tell
Reason: Origin only moved the BLEU code; the ratio=0 issue predates it, and the blamed lines are mostly reformatted docstrings.

## 7

- Origin: `81edc4fe5031` added dataloader for Panoptic Deeplab (2022-03-06)
- Fix: `5e54ed80719e` fixed import paths (2022-03-26)
- File: `official/vision/beta/projects/panoptic_maskrcnn/dataloaders/panoptic_deeplab_input.py`

Blamed lines as they were in the origin (line number in the fix's parent):

~~~text
20: from official.vision.beta.dataloaders import parser
21: from official.vision.beta.dataloaders import tf_example_decoder
22: from official.vision.beta.ops import preprocess_ops
~~~

The fix's change around those lines:

~~~diff
@@ -18,7 +18,7 @@ import numpy as np
 import tensorflow as tf
 
-from official.vision.beta.dataloaders import parser
-from official.vision.beta.dataloaders import tf_example_decoder
-from official.vision.beta.ops import preprocess_ops
+from official.vision.dataloaders import parser
+from official.vision.dataloaders import tf_example_decoder
+from official.vision.ops import preprocess_ops
 
 
~~~

Verdict: [ ] real bug origin  [x] not a bug origin  [ ] can't tell
Reason: Imports were correct when written; they broke later when vision/beta was moved.

## 8

- Origin: `39fba153bae0` Internal change (2020-07-06)
- Fix: `379f951ddd09` Fix issue with processing partial batches for CoLa dataset. (2020-08-28)
- File: `official/nlp/tasks/sentence_prediction.py`

Blamed lines as they were in the origin (line number in the fix's parent):

~~~text
162:               tf.expand_dims(tf.math.argmax(outputs, axis=1), axis=0),
~~~

The fix's change around those lines:

~~~diff
@@ -160,5 +160,6 @@ class SentencePredictionTask(base_task.Task):
       logs.update({
           'sentence_prediction':
-              tf.expand_dims(tf.math.argmax(outputs, axis=1), axis=0),
+              # Ensure one prediction along batch dimension.
+              tf.expand_dims(tf.math.argmax(outputs, axis=1), axis=1),
           'labels':
               labels,
~~~

Verdict: [ ] real bug origin  [x] not a bug origin  [ ] can't tell
Reason: Origin only reformatted the line; axis=0 was already there before it.

## 9

- Origin: `a52564cba9d4` Perfzero XLNet classifier Imdb accuracy test on 8 GPUs. (2019-09-23)
- Fix: `9616954e757d` Adds save_steps to fix squad (2019-10-21)
- File: `official/nlp/xlnet/run_classifier.py`

Blamed lines as they were in the origin (line number in the fix's parent):

~~~text
187:       save_steps=1000)
~~~

The fix's change around those lines:

~~~diff
@@ -185,5 +185,5 @@ def main(unused_argv):
       learning_rate_fn=learning_rate_fn,
       model_dir=FLAGS.model_dir,
-      save_steps=1000)
+      save_steps=FLAGS.save_steps)
 
 
~~~

Verdict: [ ] real bug origin  [x] not a bug origin  [ ] can't tell
Reason: Fix turns a hard-coded save_steps into a flag (feature for SQuAD), not a bug in the classifier line.

## 10

- Origin: `ab8febd4f66e` Merged commit includes the following changes: (#7289) (2019-07-23)
- Fix: `6d1dd03df5bc` Remove vars dedup as keras fixed it. (2019-09-05)
- File: `official/bert/model_training_utils.py`

Blamed lines as they were in the origin (line number in the fix's parent):

~~~text
234:       # De-dupes variables due to keras tracking issues.
~~~

The fix's change around those lines:

~~~diff
@@ -232,7 +232,6 @@ def run_customized_training_loop(
         train_summary_writer = None
 
-      # De-dupes variables due to keras tracking issues.
-      training_vars = list({id(v): v for v in model.trainable_variables
-                           }.values())
+      # Collects training variables.
+      training_vars = model.trainable_variables
 
       def _replicated_step(inputs):
~~~

Verdict: [ ] real bug origin  [x] not a bug origin  [ ] can't tell
Reason: Fix removes a workaround because Keras fixed its own bug; the origin's code was not the bug.

## 11

- Origin: `432a448a2a1a` Move files to core/ and common/ (2020-08-13)
- Fix: `27bda1fc2d35` Fix train_utils import (2020-08-16)
- File: `official/core/train_lib.py`

Blamed lines as they were in the origin (line number in the fix's parent):

~~~text
26: from official.common import train_utils
~~~

The fix's change around those lines:

~~~diff
@@ -24,5 +24,5 @@ import orbit
 import tensorflow as tf
 
-from official.common import train_utils
+from official.core import train_utils
 from official.core import base_task
 from official.modeling.hyperparams import config_definitions
~~~

Verdict: [x] real bug origin  [ ] not a bug origin  [ ] can't tell
Reason: Origin created core/train_utils.py but imported it from official.common, a broken import the fix corrects.

## 12

- Origin: `4680f2fa8fcc` PSv2: Replace existing `tf.distribute.experimental.ParameterServerStrategy` usage with `tf.compat.v1.distribute.experimental.ParameterServerStrategy` to prepare for the upcoming TF2 ParameterServerStrategy API release. (2020-10-01)
- Fix: `deaf1951121a` Fixes the type of the ParameterServerStrategy. (2021-03-08)
- File: `official/common/distribute_utils.py`

Blamed lines as they were in the origin (line number in the fix's parent):

~~~text
173:     return tf.compat.v1.distribute.experimental.ParameterServerStrategy()
~~~

The fix's change around those lines:

~~~diff
@@ -171,5 +171,6 @@ def get_distribution_strategy(distribution_strategy="mirrored",
 
   if distribution_strategy == "parameter_server":
-    return tf.compat.v1.distribute.experimental.ParameterServerStrategy()
+    cluster_resolver = tf.distribute.cluster_resolver.TFConfigClusterResolver()
+    return tf.distribute.experimental.ParameterServerStrategy(cluster_resolver)
 
   raise ValueError("Unrecognized Distribution Strategy: %r" %
~~~

Verdict: [ ] real bug origin  [x] not a bug origin  [ ] can't tell
Reason: The compat.v1 strategy was a deliberate choice at the time; the fix migrates to the new TF2 API.

## 13

- Origin: `803f833cd1de` Merged commit includes the following changes: (#7322) (2019-07-29)
- Fix: `6a2de9bbfd0a` Fix NCF input pipeline to avoid reading the same file multiple times in one epoch. (2020-07-21)
- File: `official/recommendation/ncf_input_pipeline.py`

Blamed lines as they were in the origin (line number in the fix's parent):

~~~text
30: 
31: NUM_SHARDS = 16
39: 
40:   files = tf.data.Dataset.list_files(input_file_pattern, shuffle=is_training)
41: 
42:   def make_dataset(files_dataset, shard_index):
43:     """Returns dataset for sharded tf record files."""
47:     files_dataset = files_dataset.shard(NUM_SHARDS, shard_index)
57:     return dataset
59:   dataset = tf.data.Dataset.range(NUM_SHARDS)
60:   map_fn = functools.partial(make_dataset, files)
61:   dataset = dataset.interleave(
62:       map_fn,
63:       cycle_length=NUM_SHARDS,
64:       num_parallel_calls=tf.data.experimental.AUTOTUNE)
~~~

The fix's change around those lines:

~~~diff
@@ -26,8 +26,6 @@ import tensorflow.compat.v2 as tf
 
 from official.recommendation import constants as rconst
-from official.recommendation import movielens
 from official.recommendation import data_pipeline
-
-NUM_SHARDS = 16
+from official.recommendation import movielens
 
 
@@ -37,15 +35,13 @@ def create_dataset_from_tf_record_files(input_file_pattern,
                                         is_training=True):
   """Creates dataset from (tf)records files for training/evaluation."""
-
-  files = tf.data.Dataset.list_files(input_file_pattern, shuffle=is_training)
-
-  def make_dataset(files_dataset, shard_index):
-    """Returns dataset for sharded tf record files."""
   if pre_batch_size != batch_size:
     raise ValueError("Pre-batch ({}) size is not equal to batch "
                      "size ({})".format(pre_batch_size, batch_size))
-    files_dataset = files_dataset.shard(NUM_SHARDS, shard_index)
-    dataset = files_dataset.interleave(
+
+  files = tf.data.Dataset.list_files(input_file_pattern, shuffle=is_training)
... (19 more lines not shown)
~~~

Verdict: [x] real bug origin  [ ] not a bug origin  [ ] can't tell
Reason: Origin wrote the 16-shard interleave over a shuffled file list, which reads files multiple times per epoch; the fix removes it.

## 14

- Origin: `a8b6963c7786` Internal change (2019-10-04)
- Fix: `7acce35d7224` Fix bug in test dataset generation (2019-10-05)
- File: `official/resnet/ctl/ctl_imagenet_main.py`

Blamed lines as they were in the origin (line number in the fix's parent):

~~~text
133:       test_ds = strategy.experimental_distribute_datasets_from_function(_test_data_fn)
~~~

The fix's change around those lines:

~~~diff
@@ -131,5 +131,6 @@ def get_input_dataset(flags_obj, strategy):
     if strategy:
       if isinstance(strategy, tf.distribute.experimental.TPUStrategy):
-      test_ds = strategy.experimental_distribute_datasets_from_function(_test_data_fn)
+        test_ds = strategy.experimental_distribute_datasets_from_function(
+            _test_data_fn)
       else:
         test_ds = strategy.experimental_distribute_dataset(_test_data_fn())
~~~

Verdict: [x] real bug origin  [ ] not a bug origin  [ ] can't tell
Reason: Origin put the test-dataset distribute block outside the eval block, so _test_data_fn is undefined when eval is skipped; the fix re-nests it.

## 15

- Origin: `c44482ab303f` Internal change (2022-03-01)
- Fix: `8746cfdf14bd` Fix trailing comma -> period (2022-06-19)
- File: `official/vision/ops/augment.py`

Blamed lines as they were in the origin (line number in the fix's parent):

~~~text
1918:   RandAugment is from the paper https://arxiv.org/abs/1909.13719,
~~~

The fix's change around those lines:

~~~diff
@@ -1916,5 +1916,5 @@ class RandAugment(ImageAugment):
   """Applies the RandAugment policy to images.
 
-  RandAugment is from the paper https://arxiv.org/abs/1909.13719,
+  RandAugment is from the paper https://arxiv.org/abs/1909.13719.
   """
 
~~~

Verdict: [ ] real bug origin  [x] not a bug origin  [ ] can't tell
Reason: Docstring punctuation only.

## 16

- Origin: `49b223b650eb` Internal change (2020-05-11)
- Fix: `9507dfe74956` Fix NCF input pipeline to avoid reading the same file multiple times in one epoch. (2020-07-21)
- File: `official/recommendation/ncf_input_pipeline.py`

Blamed lines as they were in the origin (line number in the fix's parent):

~~~text
48:     dataset = files_dataset.interleave(
~~~

The fix's change around those lines:

~~~diff
@@ -37,15 +35,13 @@ def create_dataset_from_tf_record_files(input_file_pattern,
                                         is_training=True):
   """Creates dataset from (tf)records files for training/evaluation."""
-
-  files = tf.data.Dataset.list_files(input_file_pattern, shuffle=is_training)
-
-  def make_dataset(files_dataset, shard_index):
-    """Returns dataset for sharded tf record files."""
   if pre_batch_size != batch_size:
     raise ValueError("Pre-batch ({}) size is not equal to batch "
                      "size ({})".format(pre_batch_size, batch_size))
-    files_dataset = files_dataset.shard(NUM_SHARDS, shard_index)
-    dataset = files_dataset.interleave(
+
+  files = tf.data.Dataset.list_files(input_file_pattern, shuffle=is_training)
+
+  dataset = files.interleave(
       tf.data.TFRecordDataset,
+      cycle_length=16,
       num_parallel_calls=tf.data.experimental.AUTOTUNE)
   decode_fn = functools.partial(
~~~

Verdict: [ ] real bug origin  [x] not a bug origin  [ ] can't tell
Reason: Origin only added num_parallel_calls to the interleave; the duplicate-read sharding came from an earlier commit.

## 17

- Origin: `62f9e02b3514` Internal change (2022-09-20)
- Fix: `e923b8aa3b06` Fix parsing error when handling validation expressions with inequality (2023-12-20)
- File: `official/modeling/hyperparams/params_dict.py`

Blamed lines as they were in the origin (line number in the fix's parent):

~~~text
305:               'Found inconsistency between key `{}` and key `{}`.'.format(
~~~

The fix's change around those lines:

~~~diff
@@ -298,11 +298,4 @@ class ParamsDict(object):
               'Found inconsistency between key `{}` and key `{}`.'.format(
                   tokens[0], tokens[1]))
-      elif '<' in restriction:
-        tokens = restriction.split('<')
-        _, left_v, _, right_v = _get_kvs(tokens, params_dict)
-        if left_v >= right_v:
-          raise KeyError(
-              'Found inconsistency between key `{}` and key `{}`.'.format(
-                  tokens[0], tokens[1]))
       elif '<=' in restriction:
         tokens = restriction.split('<=')
~~~

Verdict: [ ] real bug origin  [x] not a bug origin  [ ] can't tell
Reason: Origin only fixed a typo in the error message; the bad '<' branch order predates it.

## 18

- Origin: `451906e4e82f` Release MobileDet code and model, and require tf_slim installation for OD API. (#8562) (2020-05-26)
- Fix: `8da3c7ec7ced` [numpy] Fix users of NumPy APIs that are removed in NumPy 2.0. (2024-07-30)
- File: `research/object_detection/utils/ops_test.py`

Blamed lines as they were in the origin (line number in the fix's parent):

~~~text
470:                                  dtype=np.string_)
640:                                  dtype=np.string_)
~~~

The fix's change around those lines:

~~~diff
@@ -468,5 +468,5 @@ class GroundtruthFilterTest(test_case.TestCase):
     input_difficult = np.array([True, False], dtype=bool)
     input_label_types = np.array(['APPROPRIATE', 'INCORRECT'],
-                                 dtype=np.string_)
+                                 dtype=np.bytes_)
     input_confidences = np.array([0.99, 0.5], dtype=np.float32)
     valid_indices = np.array([0], dtype=np.int32)
@@ -638,5 +638,5 @@ class RetainGroundTruthWithPositiveClasses(test_case.TestCase):
     input_difficult = np.array([True, False], dtype=bool)
     input_label_types = np.array(['APPROPRIATE', 'INCORRECT'],
-                                 dtype=np.string_)
+                                 dtype=np.bytes_)
     input_confidences = np.array([0.99, 0.5], dtype=np.float32)
 
~~~

Verdict: [ ] real bug origin  [x] not a bug origin  [ ] can't tell
Reason: np.string_ was valid when written; it broke later with the NumPy 2.0 removal.

## 19

- Origin: `2521e6e3d087` mega scripts (2023-05-29)
- Fix: `f660be79698b` update & fix (2023-05-29)
- File: `official/projects/lra/moving_average_gated_attention.py`

Blamed lines as they were in the origin (line number in the fix's parent):

~~~text
18: from typing import Any, Optional
19: from absl import logging
23: from official.nlp.modeling.layers import util
84:       hidden_size=None,
88:       activation='silu',
157:     common_kwargs = dict(bias_regularizer=self._bias_regularizer,
158:                          activity_regularizer=self._activity_regularizer,
159:                          kernel_constraint=self._kernel_constraint,
160:                          bias_constraint=self._bias_constraint)
161: 
255:           inputs: a single tensor or a list of tensors. `input tensor` as the single
256:             sequence of embeddings. [`input tensor`, `attention mask`] to have the
271:         raise ValueError('Unexpected inputs to %s with length at %d' %
277:       source_tensor = input_tensor
316:     ctx_len = k.shape[1]
317: 
~~~

The fix's change around those lines:

~~~diff
@@ -16,10 +16,8 @@
 """Keras-based MegaEncoder block layer."""
 
-from typing import Any, Optional
-from absl import logging
+from typing import Any
 import tensorflow as tf
 
 from official.modeling import tf_utils
-from official.nlp.modeling.layers import util
 from official.projects.lra.exponential_moving_average import MultiHeadEMA
 
@@ -82,9 +82,8 @@ class MovingAverageGatedAttention(tf.keras.layers.Layer):
       intermediate_size,
       inner_activation=None,
-      hidden_size=None,
       dropout=0.0,
       attention_dropout=0.0,
       hidden_dropout=0.0,
-      activation='silu',
+      activation="silu",
       bidirectional=False,
       truncation=None,
@@ -155,9 +154,4 @@ class MovingAverageGatedAttention(tf.keras.layers.Layer):
     zero_init = tf.keras.initializers.Zeros()
... (38 more lines not shown)
~~~

Verdict: [ ] real bug origin  [x] not a bug origin  [ ] can't tell
Reason: Same-day cleanup (unused imports, quote style), not a bug fix.

## 20

- Origin: `9fd17d8ceff8` auto formatting: remove tailing white space etc. (2019-09-17)
- Fix: `4fa82ae1cb08` additional fix for resnet ctl benchamrk. As copybara needs exact spacing in the file, adding back the missing space. (2019-09-19)
- File: `official/resnet/ctl/ctl_imagenet_benchmark.py`

Blamed lines as they were in the origin (line number in the fix's parent):

~~~text
320:     def_flags['data_dir'] = ('[internal path redacted]/'
321:                              'imagenet-tensorflow/imagenet-2012-tfrecord')
~~~

The fix's change around those lines:

~~~diff
@@ -318,6 +318,5 @@ class Resnet50CtlBenchmarkReal(Resnet50CtlBenchmarkBase):
     def_flags = {}
     def_flags['skip_eval'] = True
-    def_flags['data_dir'] = ('[internal path redacted]/'
-                             'imagenet-tensorflow/imagenet-2012-tfrecord')
+    def_flags['data_dir'] = os.path.join(root_data_dir, 'imagenet')
     def_flags['train_steps'] = 110
     def_flags['log_steps'] = 10
~~~

Verdict: [ ] real bug origin  [x] not a bug origin  [ ] can't tell
Reason: Fix restores the formatting copybara needs and swaps an internal path, not a code bug the auto-format introduced.
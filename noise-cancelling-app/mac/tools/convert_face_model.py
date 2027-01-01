"""MediaPipe's face landmark model as a Core ML model, for the app to run with no library of Google's. Start at `main`.

    pip install coremltools tflite numpy
    python mac/tools/convert_face_model.py models/face_landmarker.task mac/app/FaceMesh.mlpackage

The model is Copyright 2020 The MediaPipe Authors, Apache License 2.0, https://developers.google.com/mediapipe. The
weights are as published; only the file format changes. It takes a 256 x 256 RGB picture of a face, 0 to 1, and gives
478 points as x, y, z in that picture's pixels, and how much it looks like a face (before a sigmoid). Only the
operations this one model uses are translated. `see/compare_trackers.py` checks the result against MediaPipe itself.
"""

from __future__ import annotations

import io
import sys
import zipfile

import coremltools as ct
import numpy as np
import tflite
from coremltools.converters.mil import Builder as mb

OPS = {value: name for name, value in vars(tflite.BuiltinOperator).items() if not name.startswith("_")}
TYPES = {tflite.TensorType.FLOAT32: np.float32, tflite.TensorType.FLOAT16: np.float16,
         tflite.TensorType.INT32: np.int32}


def main() -> None:
    task, out = sys.argv[1], sys.argv[2]
    data = zipfile.ZipFile(task).read("face_landmarks_detector.tflite")
    convert(data).save(out)


def convert(data: bytes):
    model = tflite.Model.GetRootAsModel(io.BytesIO(data).getvalue(), 0)
    graph = model.Subgraphs(0)
    constants = _constants(model, graph)
    given = int(graph.InputsAsNumpy()[0])
    shape = graph.Tensors(given).ShapeAsNumpy()

    @mb.program(input_specs=[mb.TensorSpec(shape=(1, 3, int(shape[1]), int(shape[2])))],
                opset_version=ct.target.macOS13)
    def program(picture):
        values = {given: picture}  # pictures inside run channels first
        for i in range(graph.OperatorsLength()):
            _translate(model, graph, graph.Operators(i), values, constants)
        outputs = [values[int(i)] for i in graph.OutputsAsNumpy()]
        points = mb.reshape(x=mb.transpose(x=outputs[0], perm=[0, 2, 3, 1]), shape=[1, 1434], name="points")
        score = mb.reshape(x=outputs[1], shape=[1, 1], name="score")
        return points, score

    made = ct.convert(program, minimum_deployment_target=ct.target.macOS13, convert_to="mlprogram",
                      compute_precision=ct.precision.FLOAT16)
    made.short_description = "MediaPipe face landmarks (Apache 2.0, The MediaPipe Authors)"
    return made


def _constants(model, graph) -> dict[int, np.ndarray]:
    found = {}
    for i in range(graph.TensorsLength()):
        tensor = graph.Tensors(i)
        buffer = model.Buffers(tensor.Buffer())
        if buffer.DataLength():
            raw = buffer.DataAsNumpy().tobytes()
            found[i] = np.frombuffer(raw, TYPES[tensor.Type()]).reshape(tensor.ShapeAsNumpy()).copy()
    for i in range(graph.OperatorsLength()):  # weights are stored at half precision, and widened by an operation
        op = graph.Operators(i)
        if OPS[model.OperatorCodes(op.OpcodeIndex()).BuiltinCode()] == "DEQUANTIZE":
            found[int(op.Outputs(0))] = found[int(op.Inputs(0))].astype(np.float32)
    return found


def _options(op, kind):
    options = kind()
    options.Init(op.BuiltinOptions().Bytes, op.BuiltinOptions().Pos)
    return options


def _pads(size: int, kernel: int, stride: int, same: bool) -> list[int]:
    if not same:
        return [0, 0]
    total = max((-(-size // stride) - 1) * stride + kernel - size, 0)
    return [total // 2, total - total // 2]  # TensorFlow puts the odd one after


def _translate(model, graph, op, values: dict, constants: dict) -> None:
    name = OPS[model.OperatorCodes(op.OpcodeIndex()).BuiltinCode()]
    if name == "DEQUANTIZE":
        return
    inputs = [int(i) for i in op.InputsAsNumpy()]
    out = int(op.Outputs(0))
    x = values[inputs[0]]
    if name in ("CONV_2D", "DEPTHWISE_CONV_2D"):
        values[out] = _convolve(name, op, x, constants[inputs[1]], constants[inputs[2]])
    elif name == "PRELU":
        values[out] = mb.prelu(x=x, alpha=constants[inputs[1]].reshape(-1).astype(np.float32))
    elif name == "ADD":
        assert _options(op, tflite.AddOptions).FusedActivationFunction() == 0
        values[out] = mb.add(x=x, y=values[inputs[1]])
    elif name == "MAX_POOL_2D":
        options = _options(op, tflite.Pool2DOptions)
        kernel = [options.FilterHeight(), options.FilterWidth()]
        strides = [options.StrideH(), options.StrideW()]
        assert all(size % stride == 0 for size, stride in zip(x.shape[2:], strides))
        values[out] = mb.max_pool(x=x, kernel_sizes=kernel, strides=strides, pad_type="valid")
    elif name == "PAD":
        pads = constants[inputs[1]]  # batch, height, width, channels: before and after
        order = [pads[axis] for axis in (0, 3, 1, 2)]
        values[out] = mb.pad(x=x, pad=[int(v) for pair in order for v in pair], mode="constant", constant_val=0.0)
    elif name == "LOGISTIC":
        values[out] = mb.sigmoid(x=x)
    elif name == "RESHAPE":
        values[out] = mb.transpose(x=x, perm=[0, 2, 3, 1])  # the one there is flattens a 1 x 1 picture
    else:
        raise SystemExit(f"operation {name} is not translated")


def _convolve(name: str, op, x, weight: np.ndarray, bias: np.ndarray):
    depthwise = name == "DEPTHWISE_CONV_2D"
    options = _options(op, tflite.DepthwiseConv2DOptions if depthwise else tflite.Conv2DOptions)
    strides = [options.StrideH(), options.StrideW()]
    dilations = [options.DilationHFactor(), options.DilationWFactor()]
    same = options.Padding() == tflite.Padding.SAME
    if depthwise:  # 1, height, width, channels
        assert options.DepthMultiplier() == 1
        weight, groups = weight.transpose(3, 0, 1, 2), weight.shape[3]
    else:  # out, height, width, in
        weight, groups = weight.transpose(0, 3, 1, 2), 1
    kernel = [(weight.shape[2 + k] - 1) * dilations[k] + 1 for k in range(2)]
    pads = [v for k in range(2) for v in _pads(x.shape[2 + k], kernel[k], strides[k], same)]
    made = mb.conv(x=x, weight=weight.astype(np.float32), bias=bias.astype(np.float32), strides=strides,
                   dilations=dilations, groups=groups, pad_type="custom", pad=pads)
    activation = options.FusedActivationFunction()
    assert activation in (0, 1), activation  # none or relu
    return mb.relu(x=made) if activation == 1 else made


if __name__ == "__main__":
    main()

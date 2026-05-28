from __future__ import annotations
import json
import os
import random
from dataclasses import dataclass


@dataclass
class ReferencePose:
    name: str
    description: str
    difficulty: int
    angles: dict[str, float]


class PoseLibrary:
    def __init__(self, json_path: str | None = None):
        if json_path is None:
            json_path = os.path.join(os.path.dirname(__file__), "reference_poses.json")
        self._json_path = json_path
        self._poses: list[ReferencePose] = []

    def load(self) -> None:
        with open(self._json_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        self._poses = [
            ReferencePose(
                name=p["name"],
                description=p["description"],
                difficulty=p["difficulty"],
                angles=p["angles"],
            )
            for p in data
        ]

    def get_pose(self, index: int) -> ReferencePose:
        return self._poses[index % len(self._poses)]

    def get_random_sequence(self, n: int) -> list[ReferencePose]:
        if n <= len(self._poses):
            return random.sample(self._poses, n)
        # More rounds than poses: shuffle full pools, avoid back-to-back repeats
        result = []
        last = None
        pool = self._poses.copy()
        while len(result) < n:
            random.shuffle(pool)
            for pose in pool:
                if pose is last:
                    continue
                result.append(pose)
                last = pose
                if len(result) == n:
                    break
        return result

    def count(self) -> int:
        return len(self._poses)

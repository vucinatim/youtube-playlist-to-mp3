import json
import sys


def main():
    try:
        if len(sys.argv) < 2:
            print(json.dumps({"error": "missing mp3_path"}))
            sys.exit(0)
        # Lazy imports inside try so import errors are returned as JSON
        import numpy as np

        # NumPy 2.x compatibility: restore deprecated aliases used by older deps (e.g., madmom)
        try:
            if not hasattr(np, "float"):
                np.float = float  # type: ignore[attr-defined]
            if not hasattr(np, "int"):
                np.int = int  # type: ignore[attr-defined]
            if not hasattr(np, "complex"):
                np.complex = complex  # type: ignore[attr-defined]
            if not hasattr(np, "bool"):
                np.bool = bool  # type: ignore[attr-defined]
            if not hasattr(np, "object"):
                np.object = object  # type: ignore[attr-defined]
        except Exception:
            pass

        # Python compat shim for legacy imports from 'collections'
        try:
            import collections as _collections
            import collections.abc as _abc

            for _name in ("MutableSequence", "MutableMapping", "Mapping", "Sequence"):
                if not hasattr(_collections, _name) and hasattr(_abc, _name):
                    setattr(_collections, _name, getattr(_abc, _name))
        except Exception:
            pass
        from madmom.features.beats import (
            RNNBeatProcessor as _RNN,
            DBNBeatTrackingProcessor as _DBN,
        )

        mp3_path = sys.argv[1]
        proc = _RNN()(mp3_path)
        # Use original fps to keep beat grid identical to previous behavior
        dbn = _DBN(min_bpm=60, max_bpm=200, fps=100)
        beats = dbn(proc)
        beats = np.asarray(beats, dtype=float) if beats is not None else np.array([])
        bpm = None
        if beats.size > 1:
            # Fit integer BPM to the unmodified beat times by minimizing median grid deviation
            best_bpm = None
            best_cost = None
            for candidate_bpm in range(95, 191):
                T = 60.0 / float(candidate_bpm)
                phase_candidates = beats[: min(8, beats.size)] % T
                if phase_candidates.size == 0:
                    continue
                for phi in phase_candidates:
                    r = (beats - phi) % T
                    d = np.minimum(r, T - r)
                    cost = float(np.median(d))
                    if best_cost is None or cost < best_cost:
                        best_cost = cost
                        best_bpm = candidate_bpm
            if best_bpm is not None:
                bpm = float(best_bpm)
            else:
                # Fallback to robust average of intervals if fitting fails
                ivals = np.diff(beats)
                est = 60.0 / float(np.median(ivals))
                while est < 95:
                    est *= 2
                while est > 190:
                    est /= 2
                bpm = float(round(est))
        out = {
            "bpm": bpm,
            "beats": [float(b) for b in beats] if beats.size else [],
        }
        print(json.dumps(out))
    except Exception as e:
        print(json.dumps({"error": str(e)}))
        sys.exit(0)


if __name__ == "__main__":
    main()

#!/bin/bash
#SBATCH --nodes=1
#SBATCH --partition=intelsr_short
#SBATCH --ntasks=96
#SBATCH --cpus-per-task=1
#SBATCH --time=02:00:00
#SBATCH --job-name=snowman_task5_weak
#SBATCH --output=task5_weak_%j.out
#SBATCH --error=task5_weak_%j.err
#SBATCH --exclusive

unset SLURM_EXPORT_ENV

# SLURM copies this script into a spool directory before running it, so $0
# would point there, not here -- $SLURM_SUBMIT_DIR is the reliable way to get
# back to wherever `sbatch` was actually invoked from.
cd "$SLURM_SUBMIT_DIR"

## Load modules
module purge
module load OpenMPI/4.1.6-GCC-13.2.0

## Build commands
make clean -C ../.. CXX=mpicxx
make -C ../.. CXX=mpicxx

mkdir -p task5_weak_scaling_deep_dive

# Weak scaling: per-rank work stays constant, so image_size grows with
# sqrt(n) (total pixel count, and so total work, grows linearly with n).
# Base chosen so n=96 lands close to the 1024 image size used elsewhere
# in the report (104 * sqrt(96) =~ 1019).
# Full cross of tile size x max_ray_distance x process count -- cheap enough
# to just run everything and mine specific numbers afterward, same as Task 3.
# The single true default/baseline combo (tile=16, dist=8) is skipped --
# already covered by task5_weak_scaling_default.sh.
NUM_SNOWMEN=4
TILE_SIZES=(8 16 32 64)
DISTANCES=(2 4 8 16)
PROC_COUNTS=(2 4 8 16 32 64 96)
BASE_SIZE=104
DEFAULT_TILE=16
DEFAULT_DIST=8

for dist in "${DISTANCES[@]}"; do
    for tile in "${TILE_SIZES[@]}"; do
        if [[ "$tile" == "$DEFAULT_TILE" && "$dist" == "$DEFAULT_DIST" ]]; then
            continue
        fi
        for n in "${PROC_COUNTS[@]}"; do
            pixels=$(echo "$BASE_SIZE * sqrt($n)" | bc -l | cut -d. -f1)
            echo "Weak scaling: max_ray_distance=$dist tile_size=$tile n=$n image_size=$pixels"
            out="task5_weak_scaling_deep_dive/aabb_dist${dist}_tile${tile}_n${n}_size${pixels}"
            mpirun -np "$n" ../../snowman "$pixels" $NUM_SNOWMEN $tile 1 $dist > "${out}.out"
            mv output.ppm "${out}.ppm"
        done
    done
done

echo "Task 5 weak scaling runs completed"

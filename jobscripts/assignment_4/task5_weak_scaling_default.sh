#!/bin/bash
#SBATCH --nodes=1
#SBATCH --partition=intelsr_short
#SBATCH --ntasks=96
#SBATCH --cpus-per-task=1
#SBATCH --time=01:00:00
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

mkdir -p task5_weak_scaling

# Weak scaling: per-rank work stays constant, so image_size grows with
# sqrt(n) (total pixel count, and so total work, grows linearly with n).
# Base chosen so n=96 lands close to the 1024 image size used elsewhere
# in the report (104 * sqrt(96) =~ 1019).
# Single true default/baseline combo only (tile=16, max_ray_distance=8, per
# the exercise sheet) -- every other (tile, distance) combination lives in
# task5_weak_scaling.sh instead.
NUM_SNOWMEN=4
MAX_RAY_DISTANCE=8
TILE_SIZE=16
PROC_COUNTS=(2 4 8 16 32 64 96)
BASE_SIZE=104

for n in "${PROC_COUNTS[@]}"; do
    pixels=$(echo "$BASE_SIZE * sqrt($n)" | bc -l | cut -d. -f1)
    echo "Weak scaling: tile_size=$TILE_SIZE n=$n image_size=$pixels"
    out="task5_weak_scaling/aabb_tile${TILE_SIZE}_n${n}_size${pixels}"
    mpirun -np "$n" ../../snowman "$pixels" $NUM_SNOWMEN $TILE_SIZE 1 $MAX_RAY_DISTANCE > "${out}.out"
    mv output.ppm "${out}.ppm"
done

echo "Task 5 weak scaling (default tile/distance) runs completed"

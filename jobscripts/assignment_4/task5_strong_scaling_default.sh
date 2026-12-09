#!/bin/bash
#SBATCH --nodes=1
#SBATCH --partition=intelsr_short
#SBATCH --ntasks=96
#SBATCH --cpus-per-task=1
#SBATCH --time=01:00:00
#SBATCH --job-name=snowman_task5_strong
#SBATCH --output=task5_strong_%j.out
#SBATCH --error=task5_strong_%j.err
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

mkdir -p task5_strong_scaling

# Strong scaling: fixed problem size, process count varies.
# Master-worker needs ntasks>=2 (1 master + >=1 worker).
# Single true default/baseline combo only (tile=16, max_ray_distance=8, per
# the exercise sheet) -- every other (tile, distance) combination lives in
# task5_strong_scaling.sh instead.
IMAGE_SIZE=1024
NUM_SNOWMEN=4
MAX_RAY_DISTANCE=8
TILE_SIZE=16
PROC_COUNTS=(2 4 8 16 32 64 96)

for n in "${PROC_COUNTS[@]}"; do
    echo "Strong scaling: tile_size=$TILE_SIZE n=$n"
    out="task5_strong_scaling/aabb_tile${TILE_SIZE}_n${n}"
    mpirun -np "$n" ../../snowman $IMAGE_SIZE $NUM_SNOWMEN $TILE_SIZE 1 $MAX_RAY_DISTANCE > "${out}.out"
    mv output.ppm "${out}.ppm"
done

echo "Task 5 strong scaling (default tile/distance) runs completed"

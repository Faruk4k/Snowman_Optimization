#!/bin/bash
#SBATCH --nodes=1
#SBATCH --partition=intelsr_short
#SBATCH --ntasks=96
#SBATCH --cpus-per-task=1
#SBATCH --time=00:10:00
#SBATCH --job-name=snowman_task3_naive_tile16
#SBATCH --output=task3_naive_tile16_%j.out
#SBATCH --error=task3_naive_tile16_%j.err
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

mkdir -p task3_sweep

IMAGE_SIZE=1024
NUM_SNOWMEN=4
DISTANCES=(2 4 8 16)
NAIVE_TILE_SIZE=16   # repeat of the existing tile=32 naive sweep (task3_sweep.sh)
                     # at the new tile=16 baseline, to empirically confirm naive
                     # is tile-invariant instead of only arguing it from the code

# Naive sweep at tile=16, across max_ray_distance -- mirrors the tile=32 naive
# loop in task3_sweep.sh, but writes to distinctly-named files so neither run
# overwrites the other.
for dist in "${DISTANCES[@]}"; do
    echo "Running naive: tile_size=$NAIVE_TILE_SIZE max_ray_distance=$dist"
    out="task3_sweep/naive_dist${dist}_tile16"
    mpirun -np 96 ../../snowman $IMAGE_SIZE $NUM_SNOWMEN $NAIVE_TILE_SIZE 0 $dist > "${out}.out"
    mv output.ppm "${out}.ppm"
done

echo "Task 3 naive tile=16 sweep completed"

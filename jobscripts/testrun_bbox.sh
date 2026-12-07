#!/bin/bash
#SBATCH --nodes=1
#SBATCH --partition=intelsr_devel
#SBATCH --account=tmp_hpca_workshop
#SBATCH --ntasks=4
#SBATCH --cpus-per-task=1
#SBATCH --time=01:00:00
#SBATCH --output=testrun.out
#SBATCH --error=testrun.err
#SBATCH --job-name=testrun

# first non-empty non-comment line ends SBATCH options 
unset SLURM_EXPORT_ENV

## Load modules
module purge
module load GCC/13.3.0 OpenMPI/5.0.3-GCC-13.3.0

## Build commands
make clean -C ../Snowman
make -C ../Snowman

## run commands

mpirun -n 4 ../Snowman/snowman 128 4

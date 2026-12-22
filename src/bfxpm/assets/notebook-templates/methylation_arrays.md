# DNA Methylation Array Analysis: {title}

## 📖 1. Fundamental Insights & Related Articles
- **Introduction**: DNA methylation array profiling measures CpG site methylation across the genome using Infinium EPIC / BeadChip platforms.
- **Related Articles**:
  - Aryee MJ, et al. (2014). Minfi: a flexible and comprehensive Bioconductor package for the analysis of Infinium DNA methylation microarrays. *Bioinformatics*, 30(10):1363-1369.
  - Maksimovic J, et al. (2016). Swan: Subset-quantile within array normalization for illumina infinium purified methylation data. *Genome Biology*, 13:R44.

## 🛠️ 2. Tools & Softwares
- **minfi** (v1.48.0) - Package for analyzing Illumina microarrays.
- **limma** (v3.58.0) - Linear modeling and differential methylation testing.
- **DMRcate** (v2.16.0) - De novo detection of differentially methylated regions.

## 📋 3. Step-by-Step Methods
1. **Loading Raw Data**: Load raw IDAT files into an `RGChannelSet`.
2. **Quality Control**: Evaluate sample quality using mean detection p-values.
3. **Normalization**: Apply functional normalization (`preprocessFunnorm`) or SWAN.
4. **Filtering**: Filter out cross-reactive probes and probes containing SNPs.
5. **Differential Methylation**: Test for DMPs (Probes) and DMRs (Regions).

## 💻 4. Codes & Scripts
<!-- INSERT_SCRIPTS_HERE -->
- No local matching scripts detected yet.

## 📊 5. Summary & Key Findings
- **DMP / DMR counts**: 
- **Top hyper/hypo-methylated loci**: 

## 💾 6. Data & Software Availability
- **Platform**: Illumina Infinium MethylationEPIC BeadChip.
- **Raw Manifests**: 

## 📚 7. References
- Aryee, M. J., et al. (2014). "minfi." *Bioinformatics*.
- Peters, T. J., et al. (2015). "DMRcate." *Epigenetics & Chromatin*.

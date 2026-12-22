# Exome Sequencing Variant Calling: {title}

## 📖 1. Fundamental Insights & Related Articles
- **Introduction**: Exome sequencing targets coding regions to detect rare and common pathogenic variants.
- **Related Articles**:
  - Van der Auwera GA, et al. (2013). From FastQ data to high confidence variant calls: the Genome Analysis Toolkit best practices pipeline. *Current Protocols in Bioinformatics*, 43:11.10.1-11.10.33.

## 🛠️ 2. Tools & Softwares
- **BWA-MEM** (v0.7.17) - Sequence alignment.
- **GATK** (v4.5.0.0) - HaplotypeCaller and variant filtration.
- **VEP** (v110) - Variant Effect Predictor.

## 📋 3. Step-by-Step Methods
1. **Alignment**: Align reads using BWA-MEM.
2. **Sorting & Indexing**: Sort and mark duplicates using Picard.
3. **Recalibration**: Run GATK BaseRecalibrator (BQSR).
4. **Calling**: Call variants using GATK HaplotypeCaller.
5. **Filtration & Annotation**: Filter using VQSR and annotate using VEP.

## 💻 4. Codes & Scripts
<!-- INSERT_SCRIPTS_HERE -->
- No local matching scripts detected yet.

## 📊 5. Summary & Key Findings
- 

## 💾 6. Data & Software Availability
- 

## 📚 7. References
- Van der Auwera, G. A., et al. (2013). "GATK." *Current Protocols*.

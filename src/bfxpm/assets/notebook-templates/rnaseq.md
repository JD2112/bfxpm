# RNA-Seq Differential Expression Analysis: {title}

## 📖 1. Fundamental Insights & Related Articles
- **Introduction**: Differential expression analysis of RNA-seq data aims to identify genes whose expression levels change significantly across different biological conditions.
- **Related Articles**:
  - Love MI, Huber W, Anders S (2014). Moderated estimation of fold change and dispersion for RNA-seq data with DESeq2. *Genome Biology*, 15:550.
  - Law CW, Chen Y, Shi W, Smyth GK (2014). voom: Precision weights unlock linear model analysis tools for RNA-seq read counts. *Genome Biology*, 15:R29.

## 🛠️ 2. Tools & Softwares
- **STAR** (v2.7.10a) - Fast RNA-seq read aligner.
- **Salmon** (v1.9.0) - High-speed transcript-level quantification.
- **DESeq2** (v1.42.0) - Differential gene expression analysis.
- **tximport** (v1.30.0) - Import transcript abundance measurements.

## 📋 3. Step-by-Step Methods
1. **Quality Control & Trimming**: Clean raw FASTQ files using fastp.
2. **Quantification**: Quantify transcript abundances using Salmon index.
3. **Importing Counts**: Use `tximport` to summarize transcript-level estimates to gene-level count matrices.
4. **Normalization & DE Analysis**: Run `DESeq2` Wald test or likelihood ratio test.
5. **Annotation**: Map gene IDs to HGNC/Ensembl symbols using `biomaRt`.

## 💻 4. Codes & Scripts
<!-- INSERT_SCRIPTS_HERE -->
- No local matching scripts detected yet. Run `bfxpm notebook capture` or add script reference.

## 📊 5. Summary & Key Findings
- **Quality Control**: 
- **PCA plot separation**: 
- **Top Differentially Expressed Genes (DEGs)**: 

## 💾 6. Data & Software Availability
- **Raw Data**: 
- **Reference Genome**: Ensembl GRCh38 Release 110.

## 📚 7. References
- Love, M. I., et al. (2014). "DESeq2." *Genome Biology*.
- Robinson, M. D., et al. (2010). "edgeR." *Bioinformatics*.

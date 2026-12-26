#ifndef CV_H
#define CV_H

#include "main.h"
void construirMatrizCaminhao(Instancia *inst);

void alocarTempoDrone(Instancia *inst);

int alocarMatrizCaminhao(Instancia *inst);

void alocarInstancias(Instancia *inst);

void alocarSolucao(Instancia *inst, Solucao *solucao);

void liberarSolucao(Solucao *solucao);


#endif
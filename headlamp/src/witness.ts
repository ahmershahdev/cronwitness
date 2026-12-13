import { KubeObject } from '@kinvolk/headlamp-plugin/lib/k8s/cluster';
import type { WitnessData } from './model';

export class Witness extends KubeObject<WitnessData> {
  static apiVersion = 'cronwitness.ahmershah.dev/v1alpha1';
  static apiName = 'witnesses';
  static kind = 'Witness';
  static isNamespaced = true;
}
